import os
import tempfile
import logging
import importlib
from typing import List, Dict, Any, Optional

from pydantic import BaseModel, ConfigDict
import yaml

logger = logging.getLogger("skills_server")


class SkillStoreConfig(BaseModel):
    model_config = ConfigDict(frozen=True)

    skills_dir: str
    backend: str
    cache_dir: str
    object_store_endpoint: Optional[str]
    object_store_access_key: Optional[str]
    object_store_secret_key: Optional[str]
    object_store_region: str
    object_store_bucket: Optional[str]
    object_store_secure: bool

    @staticmethod
    def from_env() -> "SkillStoreConfig":
        return SkillStoreConfig(
            skills_dir=os.getenv("SKILLS_DIR", "./skills"),
            backend=os.getenv("SKILLS_BACKEND", "local").lower(),
            cache_dir=os.getenv(
                "SKILLS_CACHE_DIR",
                os.path.join(tempfile.gettempdir(), "agent-skills-cache"),
            ),
            object_store_endpoint=os.getenv("OBJECT_STORE_ENDPOINT"),
            object_store_access_key=os.getenv("OBJECT_STORE_ACCESS_KEY"),
            object_store_secret_key=os.getenv("OBJECT_STORE_SECRET_KEY"),
            object_store_region=os.getenv("OBJECT_STORE_REGION", "us-east-1"),
            object_store_bucket=os.getenv("OBJECT_STORE_BUCKET"),
            object_store_secure=os.getenv("OBJECT_STORE_SECURE", "true").lower()
            in {"1", "true", "yes"},
        )


def is_safe_skill_name(skill_name: str) -> bool:
    return ".." not in skill_name and "/" not in skill_name and "\\" not in skill_name


def parse_frontmatter_text(content: str) -> Dict[str, Any]:
    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= 3:
            return yaml.safe_load(parts[1]) or {}
    return {}


def read_text_file(file_path: str) -> Optional[str]:
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        logger.error(f"Error reading {file_path}: {e}")
        return None


class SkillStore:
    def list_skills(self) -> List[Dict[str, str]]:
        raise NotImplementedError()

    def get_skill_dir(self, skill_name: str) -> Optional[str]:
        raise NotImplementedError()


class LocalSkillStore(SkillStore):
    def __init__(self, skills_dir: str) -> None:
        self.skills_dir = skills_dir

    def list_skills(self) -> List[Dict[str, str]]:
        results: List[Dict[str, str]] = []

        if not os.path.exists(self.skills_dir):
            return []

        for item in os.listdir(self.skills_dir):
            skill_path = os.path.join(self.skills_dir, item)
            skill_file = os.path.join(skill_path, "SKILL.md")

            if os.path.isdir(skill_path) and os.path.exists(skill_file):
                content = read_text_file(skill_file) or ""
                metadata = parse_frontmatter_text(content)
                results.append(
                    {
                        "name": metadata.get("name", item),
                        "description": metadata.get(
                            "description", "No description provided."
                        ),
                    }
                )

        return results

    def get_skill_dir(self, skill_name: str) -> Optional[str]:
        if not is_safe_skill_name(skill_name):
            return None

        path = os.path.join(self.skills_dir, skill_name)
        if os.path.isdir(path) and os.path.exists(os.path.join(path, "SKILL.md")):
            return path
        return None


class ObjectSkillStore(SkillStore):
    def __init__(self, config: SkillStoreConfig) -> None:
        if not config.object_store_bucket:
            raise ValueError("OBJECT_STORE_BUCKET is required for object store backend")

        try:
            boto3 = importlib.import_module("boto3")
            botocore_exceptions = importlib.import_module("botocore.exceptions")
            ClientError = botocore_exceptions.ClientError
        except Exception as e:
            raise ValueError("Object Store backend requires boto3 and botocore") from e

        endpoint_url = None
        if config.object_store_endpoint:
            scheme = "https" if config.object_store_secure else "http"
            endpoint_url = f"{scheme}://{config.object_store_endpoint}"

        self.bucket = config.object_store_bucket
        self.cache_dir = config.cache_dir
        self._client_error = ClientError
        self.client = boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            aws_access_key_id=config.object_store_access_key,
            aws_secret_access_key=config.object_store_secret_key,
            region_name=config.object_store_region,
        )

    def _list_skill_names(self) -> List[str]:
        names: List[str] = []
        try:
            response = self.client.list_objects_v2(
                Bucket=self.bucket,
                Delimiter="/",
            )
            for prefix in response.get("CommonPrefixes", []):
                value = prefix.get("Prefix", "").rstrip("/")
                if value:
                    names.append(value)

            if not names:
                for obj in response.get("Contents", []):
                    key = obj.get("Key", "")
                    if "/" in key:
                        names.append(key.split("/", 1)[0])

            return sorted(set(names))
        except self._client_error as e:
            logger.error(f"Error listing object store skills: {e}")
            return []

    def _get_object_text(self, key: str) -> Optional[str]:
        try:
            response = self.client.get_object(Bucket=self.bucket, Key=key)
            return response["Body"].read().decode("utf-8")
        except self._client_error as e:
            logger.error(f"Error reading object store object {key}: {e}")
            return None

    def list_skills(self) -> List[Dict[str, str]]:
        results: List[Dict[str, str]] = []

        for skill_name in self._list_skill_names():
            skill_md_key = f"{skill_name}/SKILL.md"
            content = self._get_object_text(skill_md_key)
            if not content:
                continue

            metadata = parse_frontmatter_text(content)
            results.append(
                {
                    "name": metadata.get("name", skill_name),
                    "description": metadata.get(
                        "description", "No description provided."
                    ),
                }
            )

        return results

    def _sync_skill_to_cache(self, skill_name: str) -> bool:
        prefix = f"{skill_name}/"
        cache_root = os.path.abspath(self.cache_dir)
        skill_root = os.path.abspath(os.path.join(self.cache_dir, skill_name))

        if not skill_root.startswith(cache_root):
            return False

        os.makedirs(skill_root, exist_ok=True)

        try:
            paginator = self.client.get_paginator("list_objects_v2")
            found = False
            for page in paginator.paginate(Bucket=self.bucket, Prefix=prefix):
                for obj in page.get("Contents", []):
                    key = obj.get("Key", "")
                    if key.endswith("/"):
                        continue

                    found = True
                    rel_path = key[len(prefix) :]
                    local_path = os.path.abspath(os.path.join(skill_root, rel_path))
                    if not local_path.startswith(skill_root):
                        continue

                    os.makedirs(os.path.dirname(local_path), exist_ok=True)
                    response = self.client.get_object(Bucket=self.bucket, Key=key)
                    with open(local_path, "wb") as f:
                        f.write(response["Body"].read())

            return found
        except self._client_error as e:
            logger.error(f"Error syncing skill {skill_name} from object store: {e}")
            return False

    def get_skill_dir(self, skill_name: str) -> Optional[str]:
        if not is_safe_skill_name(skill_name):
            return None

        skill_root = os.path.join(self.cache_dir, skill_name)
        skill_md = os.path.join(skill_root, "SKILL.md")

        if not os.path.exists(skill_md):
            synced = self._sync_skill_to_cache(skill_name)
            if not synced:
                return None

        if os.path.exists(skill_md):
            return skill_root
        return None


def build_skill_store(config: SkillStoreConfig) -> SkillStore:
    if config.backend in {"s3", "object_store"}:
        try:
            return ObjectSkillStore(config)
        except Exception as e:
            logger.error(f"Failed to initialize object store backend: {e}")
            return LocalSkillStore(config.skills_dir)

    return LocalSkillStore(config.skills_dir)

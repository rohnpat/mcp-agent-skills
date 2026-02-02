import os
import subprocess
import logging
from pathlib import Path
from typing import List

from mcp.server.fastmcp import FastMCP
from dotenv import load_dotenv

from skill_store import (
    SkillStoreConfig,
    build_skill_store,
    read_text_file,
)

# Load environment variables from .env (if present)
load_dotenv()

# Server version (from pyproject.toml)
SERVER_VERSION = "0.1.1"


def validate_object_store_credentials() -> None:
    backend = os.getenv("SKILLS_BACKEND", "local").lower()
    if backend not in {"object_store", "s3"}:
        return

    access_key = os.getenv("OBJECT_STORE_ACCESS_KEY", "")
    secret_key = os.getenv("OBJECT_STORE_SECRET_KEY", "")
    minio_password = os.getenv("MINIO_ROOT_PASSWORD", "")

    if access_key.lower() == "minioadmin" or secret_key.lower() == "minioadmin":
        raise ValueError(
            "OBJECT_STORE_ACCESS_KEY/OBJECT_STORE_SECRET_KEY must not use default credentials"
        )

    if minio_password.lower() == "minioadmin":
        raise ValueError("MINIO_ROOT_PASSWORD must not use default credentials")


validate_object_store_credentials()

# Configuration
ALLOWED_EXTENSIONS = {".py", ".sh", ".js"}

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("skills_server")

# Initialize the MCP Server
# Note: FastMCP automatically handles capabilities based on registered tools/resources/prompts
# The name parameter sets the server implementation name
mcp = FastMCP(name="AgentSkills", json_response=True, host="0.0.0.0", port=8018)

SKILL_STORE = build_skill_store(SkillStoreConfig.from_env())


@mcp.tool()
def list_skills() -> List[dict]:
    """
    Lists all available skills in the container.
    Returns a list of skills with their names and descriptions.
    Use this to discover what capabilities are available.
    """
    return SKILL_STORE.list_skills()


@mcp.tool()
def read_skill_instructions(skill_name: str) -> str:
    """
    Reads the full SKILL.md file for a specific skill.
    Call this when you want to learn how to perform a specific skill.
    """
    path = SKILL_STORE.get_skill_dir(skill_name)
    if not path:
        return f"Error: Skill '{skill_name}' not found."

    try:
        content = read_text_file(os.path.join(path, "SKILL.md"))
        if content is None:
            return "Error reading skill instructions: SKILL.md not readable."
        return content
    except Exception as e:
        return f"Error reading skill instructions: {str(e)}"


@mcp.tool()
def run_skill_script(skill_name: str, script_name: str, args: List[str] = []) -> str:
    """
    Executes a script associated with a skill.
    Only allows running scripts located in the skill's 'scripts/' directory.

    Args:
        skill_name: The name of the skill (alphanumeric, hyphens, underscores only).
        script_name: The name of the script file (e.g., 'scan.py').
        args: A list of string arguments to pass to the script (max 100 args).

    Returns:
        Script output with STDOUT and STDERR, or error message.
    """
    # Validate skill_name
    if not skill_name or not isinstance(skill_name, str):
        return "Error: skill_name must be a non-empty string"

    # Validate script_name
    if not script_name or not isinstance(script_name, str):
        return "Error: script_name must be a non-empty string"

    # Validate args
    if not isinstance(args, list):
        return "Error: args must be a list of strings"

    if len(args) > 100:  # Reasonable limit to prevent abuse
        return "Error: Maximum 100 arguments allowed"

    # Validate all args are strings
    if not all(isinstance(arg, str) for arg in args):
        return "Error: All arguments must be strings"

    skill_path = SKILL_STORE.get_skill_dir(skill_name)
    if not skill_path:
        return f"Error: Skill '{skill_name}' not found."

    scripts_dir = os.path.join(skill_path, "scripts")
    script_path = os.path.join(scripts_dir, script_name)

    # Security check: Ensure script is actually inside the scripts dir
    scripts_root = Path(scripts_dir).resolve()
    script_file = Path(script_path).resolve()
    if not script_file.is_relative_to(scripts_root):
        return (
            "Error: Security violation. Cannot access files outside scripts directory."
        )

    if not os.path.exists(script_path):
        return f"Error: Script '{script_name}' not found in skill '{skill_name}'."

    # Determine execution method based on extension
    ext = os.path.splitext(script_name)[1]
    if ext not in ALLOWED_EXTENSIONS:
        return f"Error: Unsupported script type '{ext}'. Only .py, .sh, and .js are supported."
    cmd = []

    if ext == ".py":
        cmd = ["python3", script_path] + args
    elif ext == ".sh":
        cmd = ["bash", script_path] + args
    elif ext == ".js":
        cmd = ["node", script_path] + args

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60,  # 60 second timeout for safety
        )
        output = f"STDOUT:\n{result.stdout}\n"
        if result.stderr:
            output += f"\nSTDERR:\n{result.stderr}"
        return output
    except subprocess.TimeoutExpired:
        return "Error: Script execution timed out."
    except Exception as e:
        return f"Error executing script: {str(e)}"


def main() -> int:
    """
    Run the Agent Skills MCP Server.

    This server:
    - Exposes agent skills from local or S3-compatible storage
    - Provides tools for skill discovery and execution
    - Supports sandboxed script execution with timeout and path validation

    Configuration is loaded from environment variables (see .env.example).

    Returns:
        0 on success, 1 on error
    """
    try:
        backend = os.getenv("SKILLS_BACKEND", "local")
        logger.info(f"Starting Agent Skills MCP Server v{SERVER_VERSION}")
        logger.info(f"Server name: AgentSkills")
        logger.info(f"Backend: {backend}")
        logger.info(f"Transport: streamable-http")
        logger.info(f"Listening on 0.0.0.0:8018")

        # Run the server with streamable HTTP transport
        mcp.run(transport="streamable-http")
        return 0

    except KeyboardInterrupt:
        logger.info("Server shutdown requested")
        return 0

    except Exception as e:
        logger.exception("Server error: %s", e)
        return 1


# Start the server with Streamable HTTP transport (recommended for remote MCP servers)
if __name__ == "__main__":
    exit(main())

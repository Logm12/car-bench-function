import time
import logging
from typing import Dict, Any, Callable, Optional, Tuple
from src.tools.registry import registry
from src.tools.validator import validate_arguments

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("ToolExecutor")

# Execution Lifecycle Statuses
STATUS_IDLE = "IDLE"
STATUS_VALIDATING = "VALIDATING"
STATUS_EXECUTING = "EXECUTING"
STATUS_RETRYING = "RETRYING"
STATUS_SUCCESS = "SUCCESS"
STATUS_FAILED = "FAILED"

class RecoverableError(Exception):
    """Exception raised for temporary failures that can be retried (e.g. network timeouts)."""
    pass

class ToolExecutor:
    def __init__(self, default_max_retries: int = 3, default_retry_delay_sec: float = 0.5):
        self.default_max_retries = default_max_retries
        self.default_retry_delay_sec = default_retry_delay_sec
        self.status = STATUS_IDLE

    def execute(self, tool_name: str, arguments: Dict[str, Any], callback: Optional[Callable[[str, Dict[str, Any]], None]] = None) -> Dict[str, Any]:
        """
        Executes a registered tool by name with arguments.
        Provides parameter validation and automatic retries for recoverable errors.
        """
        def update_status(new_status: str, meta: Dict[str, Any] = None):
            self.status = new_status
            if callback:
                callback(new_status, meta or {})
            logger.info(f"Tool '{tool_name}' Status: {new_status} | Meta: {meta}")

        update_status(STATUS_VALIDATING, {"arguments": arguments})

        # 1. Retrieve Schema & Function
        schema = registry.get_schema(tool_name)
        tool_func = registry.get_tool(tool_name)

        if not schema or not tool_func:
            err_msg = f"Tool '{tool_name}' is not registered in the system."
            update_status(STATUS_FAILED, {"error": "TOOL_NOT_FOUND", "message": err_msg})
            return {
                "status": "error",
                "error_code": "TOOL_NOT_FOUND",
                "message": err_msg
            }

        # 2. Validate parameters against schema
        is_valid, error_msg, cleaned_args = validate_arguments(schema, arguments)
        if not is_valid:
            update_status(STATUS_FAILED, {"error": "INVALID_ARGUMENTS", "message": error_msg})
            return {
                "status": "error",
                "error_code": "INVALID_ARGUMENTS",
                "message": error_msg
            }

        # 3. Execution with Retry Logic
        update_status(STATUS_EXECUTING, {"cleaned_arguments": cleaned_args})
        
        # Read retry configuration from function metadata or use defaults
        max_retries = getattr(tool_func, "max_retries", self.default_max_retries)
        retry_delay = getattr(tool_func, "retry_delay_sec", self.default_retry_delay_sec)
        
        attempts = 0
        while True:
            try:
                attempts += 1
                result = tool_func(**cleaned_args)
                
                # Successful execution
                update_status(STATUS_SUCCESS, {"attempts": attempts, "result_summary": str(result)[:100]})
                return {
                    "status": "success",
                    "data": result
                }
                
            except RecoverableError as e:
                # Recoverable error, check if we can retry
                if attempts < max_retries:
                    backoff = retry_delay * (2 ** (attempts - 1)) # Exponential Backoff
                    update_status(STATUS_RETRYING, {
                        "attempt": attempts,
                        "max_retries": max_retries,
                        "error": type(e).__name__,
                        "message": str(e),
                        "next_retry_in_sec": backoff
                    })
                    time.sleep(backoff)
                else:
                    # Exceeded max retries
                    err_msg = f"Failed after {attempts} attempts. Last error: {str(e)}"
                    update_status(STATUS_FAILED, {"error": "EXECUTION_TIMEOUT", "message": err_msg})
                    return {
                        "status": "error",
                        "error_code": "EXECUTION_TIMEOUT",
                        "message": err_msg
                    }
                    
            except Exception as e:
                # Fatal/non-recoverable exception (e.g. ValueError, KeyError, programming errors)
                err_msg = f"Fatal execution error: {str(e)}"
                update_status(STATUS_FAILED, {"error": "EXECUTION_FAILED", "message": err_msg})
                return {
                    "status": "error",
                    "error_code": "EXECUTION_FAILED",
                    "message": err_msg
                }

# Global executor instance
executor = ToolExecutor()

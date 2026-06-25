import time
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, Dict, List, Optional

from src.state.vehicle_state_store import reset_current_vehicle_state_id, set_current_vehicle_state_id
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

    @staticmethod
    def _error_result(error_code: str, message: str) -> Dict[str, Any]:
        return {
            "status": "error",
            "error_code": error_code,
            "message": message,
        }

    def execute(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        callback: Optional[Callable[[str, Dict[str, Any]], None]] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Executes a registered tool by name with arguments.
        Provides parameter validation and automatic retries for recoverable errors.
        """
        def update_status(new_status: str, meta: Dict[str, Any] = None):
            self.status = new_status
            if callback:
                callback(new_status, meta or {})
            logger.info("Tool '%s' Status: %s | Meta: %s", tool_name, new_status, meta)

        update_status(STATUS_VALIDATING, {"arguments": arguments})

        # 1. Retrieve Schema & Function
        definition = registry.get_definition(tool_name)
        schema = definition.schema if definition else None
        tool_func = definition.function if definition else None

        if not schema or not tool_func:
            err_msg = f"Tool '{tool_name}' is not registered in the system."
            update_status(STATUS_FAILED, {"error": "TOOL_NOT_FOUND", "message": err_msg})
            return self._error_result("TOOL_NOT_FOUND", err_msg)

        # 2. Validate parameters against schema
        is_valid, error_msg, cleaned_args = validate_arguments(
            schema,
            arguments,
            definition.schema_model,
        )
        if not is_valid:
            update_status(STATUS_FAILED, {"error": "INVALID_ARGUMENTS", "message": error_msg})
            return self._error_result("INVALID_ARGUMENTS", error_msg)

        # 3. Execution with Retry Logic
        update_status(STATUS_EXECUTING, {"cleaned_arguments": cleaned_args})
        
        # Read retry configuration from function metadata or use defaults
        max_retries = getattr(tool_func, "max_retries", self.default_max_retries)
        retry_delay = getattr(tool_func, "retry_delay_sec", self.default_retry_delay_sec)
        
        attempts = 0
        while True:
            context_token = set_current_vehicle_state_id((context or {}).get("vehicle_state_id"))
            try:
                attempts += 1
                result = tool_func(**cleaned_args)

                if isinstance(result, dict) and result.get("status") == "error":
                    err_msg = result.get("message", "Tool returned a business error.")
                    update_status(STATUS_FAILED, {"error": "TOOL_EXECUTION_ERROR", "message": err_msg})
                    return self._error_result("TOOL_EXECUTION_ERROR", err_msg)
                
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
                    return self._error_result("EXECUTION_TIMEOUT", err_msg)
                    
            except ValueError as e:
                err_msg = f"Tool execution error: {str(e)}"
                update_status(STATUS_FAILED, {"error": "TOOL_EXECUTION_ERROR", "message": err_msg})
                return self._error_result("TOOL_EXECUTION_ERROR", err_msg)

            except Exception as e:
                err_msg = f"Fatal execution error: {str(e)}"
                update_status(STATUS_FAILED, {"error": "EXECUTION_FAILED", "message": err_msg})
                return self._error_result("EXECUTION_FAILED", err_msg)
            finally:
                reset_current_vehicle_state_id(context_token)

    def execute_many(self, tool_calls: List[Dict[str, Any]], context: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Run independent tool groups concurrently and preserve input ordering."""
        if not tool_calls:
            return []

        grouped_calls: Dict[str, List[tuple]] = {}
        for index, tool_call in enumerate(tool_calls):
            name = tool_call["name"]
            definition = registry.get_definition(name)
            concurrency_key = definition.concurrency_key if definition else None
            group_key = concurrency_key or f"__independent_{index}"
            grouped_calls.setdefault(group_key, []).append((index, tool_call))

        ordered_results: List[Optional[Dict[str, Any]]] = [None] * len(tool_calls)

        def run_group(items: List[tuple]) -> None:
            for index, tool_call in items:
                ordered_results[index] = self.execute(tool_call["name"], tool_call.get("args", {}), context=context)

        with ThreadPoolExecutor(max_workers=len(grouped_calls)) as pool:
            futures = [pool.submit(run_group, items) for items in grouped_calls.values()]
            for future in futures:
                future.result()

        return [result for result in ordered_results if result is not None]

# Global executor instance
executor = ToolExecutor()

"""
Configuration Parser Module
Handles dynamic parsing of YAML configuration files for the test framework.
"""

import yaml
import os
import logging
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)


class ConfigParser:
    """
    Parses and validates YAML configuration files.
    Provides methods to access configuration values dynamically.
    """
    
    def __init__(self, config_dir: str = "config"):
        """
        Initialize the configuration parser.
        
        Args:
            config_dir: Directory containing configuration files
        """
        self.config_dir = config_dir
        self._config: Dict[str, Any] = {}
        self._test_cases: Dict[str, Any] = {}
    
    def load_config(self, filename: str = "config.yaml") -> Dict[str, Any]:
        """
        Load the main configuration file.
        
        Args:
            filename: Name of the configuration file
            
        Returns:
            Parsed configuration dictionary
        """
        config_path = os.path.join(self.config_dir, filename)
        logger.info(f"Loading configuration from: {config_path}")
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                self._config = yaml.safe_load(f)
                logger.info("Configuration loaded successfully")
                return self._config
        except FileNotFoundError:
            logger.error(f"Configuration file not found: {config_path}")
            raise
        except yaml.YAMLError as e:
            logger.error(f"Error parsing YAML configuration: {e}")
            raise
    
    def load_test_cases(self, filename: str = "test_cases.yaml") -> Dict[str, Any]:
        """
        Load test case definitions from YAML file.
        
        Args:
            filename: Name of the test cases file
            
        Returns:
            Parsed test cases dictionary
        """
        test_cases_path = os.path.join(self.config_dir, filename)
        logger.info(f"Loading test cases from: {test_cases_path}")
        
        try:
            with open(test_cases_path, 'r', encoding='utf-8') as f:
                self._test_cases = yaml.safe_load(f)
                logger.info("Test cases loaded successfully")
                return self._test_cases
        except FileNotFoundError:
            logger.error(f"Test cases file not found: {test_cases_path}")
            raise
        except yaml.YAMLError as e:
            logger.error(f"Error parsing YAML test cases: {e}")
            raise
    
    def get_api_config(self) -> Dict[str, Any]:
        """Get API configuration section."""
        return self._config.get('api', {})
    
    def get_auth_config(self) -> Dict[str, Any]:
        """Get authentication configuration section."""
        return self._config.get('auth', {})
    
    def get_execution_config(self) -> Dict[str, Any]:
        """Get execution configuration section."""
        return self._config.get('execution', {})
    
    def get_logging_config(self) -> Dict[str, Any]:
        """Get logging configuration section."""
        return self._config.get('logging', {})
    
    def get_enabled_test_cases(self) -> List[Dict[str, Any]]:
        """
        Get all enabled test cases.
        
        Returns:
            List of enabled test case configurations
        """
        test_cases = self._test_cases.get('test_cases', [])
        return [tc for tc in test_cases if tc.get('enabled', True)]
    
    def get_mock_connection_config(self) -> Dict[str, Any]:
        """Get mock connection configuration."""
        return self._test_cases.get('mock_connections', {})
    
    def get_endpoint(self, endpoint_name: str) -> str:
        """
        Get full URL for a specific API endpoint.
        
        Args:
            endpoint_name: Name of the endpoint (e.g., 'login', 'tenants')
            
        Returns:
            Full endpoint URL
        """
        api_config = self.get_api_config()
        base_url = api_config.get('base_url', '')
        endpoints = api_config.get('endpoints', {})
        endpoint_path = endpoints.get(endpoint_name, '')
        return f"{base_url}{endpoint_path}"
    
    def validate_config(self) -> bool:
        """
        Validate that all required configuration keys are present.
        
        Returns:
            True if configuration is valid
        """
        required_api_keys = ['base_url', 'endpoints']
        required_auth_keys = ['username', 'password']
        
        api_config = self.get_api_config()
        auth_config = self.get_auth_config()
        
        for key in required_api_keys:
            if key not in api_config:
                logger.error(f"Missing required API configuration key: {key}")
                return False
        
        for key in required_auth_keys:
            if key not in auth_config:
                logger.error(f"Missing required auth configuration key: {key}")
                return False
        
        logger.info("Configuration validation passed")
        return True


def setup_logging(config: Dict[str, Any]) -> None:
    """
    Setup logging based on configuration.
    
    Args:
        config: Logging configuration dictionary
    """
    log_level = config.get('level', 'INFO')
    log_format = config.get('format', '%(asctime)s - %(levelname)s - %(message)s')
    
    logging.basicConfig(
        level=getattr(logging, log_level.upper(), logging.INFO),
        format=log_format
    )
    logger.info(f"Logging configured with level: {log_level}")

"""
API Client Module
Handles all HTTP interactions with the mock load balancer API.
Includes authentication, session management, and API operations.
"""

import requests
import logging
import time
from typing import Dict, Any, Optional, List
from requests.auth import HTTPBasicAuth

logger = logging.getLogger(__name__)


class APIClient:
    """
    HTTP client for interacting with the mock load balancer API.
    Handles registration, login, and authenticated API calls.
    """
    
    def __init__(self, base_url: str, timeout: int = 30, retry_count: int = 3):
        """
        Initialize the API client.
        
        Args:
            base_url: Base URL of the API server
            timeout: Request timeout in seconds
            retry_count: Number of retries for failed requests
        """
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.retry_count = retry_count
        self.token: Optional[str] = None
        self.session = requests.Session()
        
        logger.info(f"API Client initialized with base URL: {self.base_url}")
    
    def register(self, username: str, password: str) -> bool:
        """
        Register a new user account.
        
        Args:
            username: Username for registration
            password: Password for registration
            
        Returns:
            True if registration successful or user already exists
        """
        url = f"{self.base_url}/register"
        payload = {
            "username": username,
            "password": password
        }
        
        logger.info(f"Attempting to register user: {username}")
        
        try:
            response = self.session.post(url, json=payload, timeout=self.timeout)
            
            if response.status_code == 201:
                logger.info("Registration successful")
                return True
            elif response.status_code == 409:
                logger.info("User already exists, proceeding to login")
                return True
            else:
                logger.warning(f"Registration returned status {response.status_code}: {response.text}")
                return True  # Continue anyway, might already be registered
                
        except requests.RequestException as e:
            logger.error(f"Registration request failed: {e}")
            raise
    
    def login(self, username: str, password: str) -> str:
        """
        Login and obtain authentication token.
        Uses Basic Auth as specified in the API documentation.
        
        Args:
            username: Username for login
            password: Password for login
            
        Returns:
            Authentication token
        """
        url = f"{self.base_url}/login"
        
        logger.info(f"Attempting login for user: {username}")
        
        try:
            response = self.session.post(
                url,
                auth=HTTPBasicAuth(username, password),
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                data = response.json()
                self.token = data.get('token')
                
                if self.token:
                    logger.info("Login successful, token obtained")
                    return self.token
                else:
                    logger.error("Login response did not contain token")
                    raise ValueError("No token in login response")
            else:
                logger.error(f"Login failed with status {response.status_code}: {response.text}")
                raise ValueError(f"Login failed: {response.text}")
                
        except requests.RequestException as e:
            logger.error(f"Login request failed: {e}")
            raise
    
    def _get_auth_headers(self) -> Dict[str, str]:
        """
        Get headers with Bearer token authentication.
        
        Returns:
            Headers dictionary with Authorization
        """
        if not self.token:
            raise ValueError("Not authenticated. Call login() first.")
        
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
    
    def _make_request(
        self,
        method: str,
        endpoint: str,
        payload: Optional[Dict] = None,
        params: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Make an authenticated API request with retry logic.
        
        Args:
            method: HTTP method (GET, POST, PUT, DELETE)
            endpoint: API endpoint path
            payload: Request body for POST/PUT
            params: Query parameters
            
        Returns:
            Response JSON data
        """
        url = f"{self.base_url}{endpoint}"
        headers = self._get_auth_headers()
        
        for attempt in range(self.retry_count):
            try:
                logger.debug(f"Request {method} {url} (attempt {attempt + 1})")
                
                response = self.session.request(
                    method=method,
                    url=url,
                    headers=headers,
                    json=payload,
                    params=params,
                    timeout=self.timeout
                )
                
                response.raise_for_status()
                
                if response.content:
                    return response.json()
                return {}
                
            except requests.HTTPError as e:
                logger.warning(f"HTTP error on attempt {attempt + 1}: {e}")
                if attempt == self.retry_count - 1:
                    raise
                time.sleep(1)
                
            except requests.RequestException as e:
                logger.warning(f"Request error on attempt {attempt + 1}: {e}")
                if attempt == self.retry_count - 1:
                    raise
                time.sleep(1)
        
        raise RuntimeError("All retry attempts failed")
    
    def get(self, endpoint: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Make a GET request.
        
        Args:
            endpoint: API endpoint
            params: Query parameters
            
        Returns:
            Response data
        """
        return self._make_request("GET", endpoint, params=params)
    
    def post(self, endpoint: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Make a POST request.
        
        Args:
            endpoint: API endpoint
            payload: Request body
            
        Returns:
            Response data
        """
        return self._make_request("POST", endpoint, payload=payload)
    
    def put(self, endpoint: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Make a PUT request.
        
        Args:
            endpoint: API endpoint
            payload: Request body
            
        Returns:
            Response data
        """
        return self._make_request("PUT", endpoint, payload=payload)
    
    def delete(self, endpoint: str) -> Dict[str, Any]:
        """
        Make a DELETE request.
        
        Args:
            endpoint: API endpoint
            
        Returns:
            Response data
        """
        return self._make_request("DELETE", endpoint)
    
    # Specific API Methods
    
    def get_tenants(self) -> List[Dict[str, Any]]:
        """
        Fetch all tenants from the API.
        
        Returns:
            List of tenant objects
        """
        logger.info("Fetching tenants...")
        response = self.get("/api/tenant")
        
        if isinstance(response, dict) and 'results' in response:
            return response['results']
        elif isinstance(response, list):
            return response
        return []
    
    def get_virtual_services(self) -> List[Dict[str, Any]]:
        """
        Fetch all virtual services from the API.
        
        Returns:
            List of virtual service objects
        """
        logger.info("Fetching virtual services...")
        response = self.get("/api/virtualservice")
        
        if isinstance(response, dict) and 'results' in response:
            return response['results']
        elif isinstance(response, list):
            return response
        return []
    
    def get_service_engines(self) -> List[Dict[str, Any]]:
        """
        Fetch all service engines from the API.
        
        Returns:
            List of service engine objects
        """
        logger.info("Fetching service engines...")
        response = self.get("/api/serviceengine")
        
        if isinstance(response, dict) and 'results' in response:
            return response['results']
        elif isinstance(response, list):
            return response
        return []
    
    def get_virtual_service_by_uuid(self, uuid: str) -> Dict[str, Any]:
        """
        Fetch a specific virtual service by UUID.
        
        Args:
            uuid: Virtual service UUID
            
        Returns:
            Virtual service object
        """
        logger.info(f"Fetching virtual service with UUID: {uuid}")
        return self.get(f"/api/virtualservice/{uuid}")
    
    def update_virtual_service(self, uuid: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update a virtual service.
        
        Args:
            uuid: Virtual service UUID
            payload: Update payload
            
        Returns:
            Updated virtual service object
        """
        logger.info(f"Updating virtual service {uuid} with payload: {payload}")
        return self.put(f"/api/virtualservice/{uuid}", payload)
    
    def find_virtual_service_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Find a virtual service by its name.
        
        Args:
            name: Name of the virtual service
            
        Returns:
            Virtual service object or None if not found
        """
        logger.info(f"Searching for virtual service with name: {name}")
        virtual_services = self.get_virtual_services()
        
        for vs in virtual_services:
            if vs.get('name') == name:
                logger.info(f"Found virtual service: {name}")
                return vs
        
        logger.warning(f"Virtual service not found: {name}")
        return None

"""
Middleware for automatic request logging
"""
import logging
from django.utils.deprecation import MiddlewareMixin
from .utils import get_client_ip, log_action

logger = logging.getLogger('school_management')


class AuditMiddleware(MiddlewareMixin):
    """
    Automatically log authenticated user requests.
    Provides basic request tracking without being too verbose.
    """
    
    # Paths to exclude from logging (to reduce noise)
    EXCLUDED_PATHS = [
        '/static/',
        '/media/',
        '/favicon.ico',
        '/__debug__/',
    ]
    
    def process_request(self, request):
        """Log incoming requests from authenticated users"""
        
        # Skip excluded paths
        if any(request.path.startswith(path) for path in self.EXCLUDED_PATHS):
            return None
        
        # Only log authenticated users
        if request.user.is_authenticated:
            ip = get_client_ip(request)
            logger.debug(
                f"Request: {request.method} {request.path} - "
                f"User: {request.user.username} - IP: {ip}"
            )
        
        return None
    
    def process_exception(self, request, exception):
        """Log exceptions that occur during request processing"""
        
        if request.user.is_authenticated:
            logger.error(
                f"Exception in {request.path} - "
                f"User: {request.user.username} - "
                f"Error: {str(exception)}",
                exc_info=True
            )
        else:
            logger.error(
                f"Exception in {request.path} - "
                f"Anonymous - Error: {str(exception)}",
                exc_info=True
            )
        
        return None

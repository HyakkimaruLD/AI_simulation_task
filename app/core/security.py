from fastapi import Header, HTTPException, status
from app.core.config import settings


async def verify_internal_token(x_service_token: str = Header(...)):
    """Verify internal service token"""
    if x_service_token != settings.INTERNAL_SERVICE_TOKEN:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid service token"
        )
    return x_service_token


async def verify_admin_token(x_admin_token: str = Header(...)):
    """Verify admin token"""
    if x_admin_token != settings.ADMIN_TOKEN:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin token"
        )
    return x_admin_token


# Заглушка для user token (в реальному проекті буде JWT)
async def get_current_user_id(authorization: str = Header(...)) -> str:
    """Get current user ID from authorization header"""
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header"
        )
    
    # В реальному проекті тут буде декодування JWT токену
    # Для тестування просто витягуємо user_id після Bearer
    token = authorization.replace("Bearer ", "")
    
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token is required"
        )
    
    return token

from fastapi import Depends, HTTPException, Request, status

from techlit_common.policy import Actor


def get_actor(request: Request) -> Actor:
    actor_id = request.headers.get("X-Dev-User", "anonymous")
    request.state.actor_id = actor_id
    permissions = {
        permission.strip()
        for permission in request.headers.get("X-Dev-Permissions", "").split(",")
        if permission.strip()
    }
    return Actor(permissions=frozenset(permissions))


def require_permission(permission: str):
    def dependency(actor: Actor = Depends(get_actor)) -> Actor:
        if permission not in actor.permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "FORBIDDEN", "message": f"Missing permission: {permission}"},
            )
        return actor

    return dependency

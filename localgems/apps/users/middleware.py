class ActiveRoleMiddleware:
    """
    Injects the user's current active role into every request
    so templates can branch on it without extra context variables.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            request.active_role = request.user.active_role
        else:
            request.active_role = None
        return self.get_response(request)

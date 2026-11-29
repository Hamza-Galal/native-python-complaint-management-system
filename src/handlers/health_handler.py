class HealthHandler:

    @staticmethod
    def handle(request):
        return 200 ,{
            "status": "UP",
            "message": "Complaint Management System is running"
        }
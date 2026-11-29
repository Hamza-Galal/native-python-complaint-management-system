from dtos.Response.registration_response import RegisterResponse

class UserMapper:
    @staticmethod
    def to_register_response(user)-> RegisterResponse:
        return RegisterResponse(
            id= user.id,
            name= user.name,
            email= user.email,
            role= user.role.value,
            customer_id= user.customer_id,
            agent_id= user.agent_id,
        )
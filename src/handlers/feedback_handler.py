from handlers.auth_handler import AuthHandler
from mappers.feedback_mapper import FeedbackMapper
from utils.json_utils import JSONUtils
from exceptions.invalid_feedback_exception import InvalidFeedbackException


class FeedbackHandler:

    def __init__(self, authentication_service, feedback_service):
        self.authentication_service = authentication_service
        self.feedback_service = feedback_service

    def _authenticate(self, request):
        token = AuthHandler.get_bearer_token(request)
        return self.authentication_service.validate_token(token)

    @staticmethod
    def _body(request):
        data = JSONUtils.parse_request_body(request["body"])
        if not isinstance(data, dict):
            raise InvalidFeedbackException(
                "Request body must be a JSON object"
            )
        return data

    def submit(self, request):
        actor = self._authenticate(request)
        feedback_request = FeedbackMapper.from_submit_dict(
            self._body(request)
        )
        feedback = self.feedback_service.submit_feedback(
            actor, request["path_params"]["complaintId"], feedback_request
        )
        return 201, FeedbackMapper.to_response(feedback).to_dict()
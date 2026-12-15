from handlers.auth_handler import AuthHandler
from mappers.comment_mapper import CommentMapper
from utils.json_utils import JSONUtils
from exceptions.invalid_comment_exception import InvalidCommentException


class CommentHandler:

    def __init__(self, authentication_service, comment_service):
        self.authentication_service = authentication_service
        self.comment_service = comment_service

    def _authenticate(self, request):
        token = AuthHandler.get_bearer_token(request)
        return self.authentication_service.validate_token(token)

    @staticmethod
    def _body(request):
        data = JSONUtils.parse_request_body(request["body"])

        if not isinstance(data, dict):
            raise InvalidCommentException("Request body must be a JSON object")

        return data

    def create(self, request):
        actor = self._authenticate(request)
        complaint_id = request["path_params"]["complaintId"]

        create_request = CommentMapper.from_create_dict(self._body(request))

        comment = self.comment_service.create(
            actor,
            complaint_id,
            create_request
        )

        return 201, CommentMapper.to_response(comment).to_dict()

    def get_by_complaint_id(self, request):
        actor = self._authenticate(request)
        complaint_id = request["path_params"]["complaintId"]

        comments = self.comment_service.get_by_complaint_id(
            actor,
            complaint_id
        )

        return 200, [
            CommentMapper.to_response(comment).to_dict()
            for comment in comments
        ]
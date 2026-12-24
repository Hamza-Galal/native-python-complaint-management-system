from exceptions.invalid_complaint_data_exception import InvalidComplaintDataException


class ComplaintValidator:

    @staticmethod
    def validate_create_request(request):

        if not isinstance(request.title, str) or not request.title.strip():
            raise InvalidComplaintDataException("Title is required.")

        if len(request.title.strip()) > 150:
            raise InvalidComplaintDataException(
                "Title cannot exceed 150 characters."
            )

        if (not isinstance(request.description, str)
            or not request.description.strip()
        ):
            raise InvalidComplaintDataException("Description is required.")
        
        if len(request.description.strip()) > 2000:
            raise InvalidComplaintDataException(
                "Description cannot exceed 2000 characters."
            )

        if not isinstance(request.category_id, str) or not request.category_id.strip():
            raise InvalidComplaintDataException(
                "Category ID is required and must be a string."
            )
        request.category_id = request.category_id.strip()
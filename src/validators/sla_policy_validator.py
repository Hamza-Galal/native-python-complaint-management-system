from exceptions.sla_calculation_exception import SlaCalculationException


class SlaPolicyValidator:

    @staticmethod
    def validate(policy):
        if policy.target_hours <= 0:
            raise SlaCalculationException(
                "SLA target hours must be greater than zero"
            )
        return policy

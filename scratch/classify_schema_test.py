from pydantic import ValidationError

from app.schemas import ClassifyRequest, ClassifyResponse

# Valid request
request = ClassifyRequest(text="Production server is down")
print(request)

# Valid classification
result = ClassifyResponse(
    label="incident", confidence=0.98, reason="Production server outage"
)
print(result)

# Invalid label
try:
    ClassifyResponse(label="complaint", confidence=0.98, reason="Test")
except ValidationError as error:
    print("Invalid label:", error)

# Invalid confidence
try:
    ClassifyResponse(label="incident", confidence=1.5, reason="Test")
except ValidationError as error:
    print("Invalid confidence:", error)

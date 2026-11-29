
from pydantic import ValidationError
from app.modules.users.schemas import UserCreate


# Test 1: Valid registration data
print("TEST 1: Valid user")

try:
    user = UserCreate(
        name="  Ateeb  ",
        username="ateeb123",
        email="ateeb@example.com",
        password="Password123"
    )

    print("PASS: User created successfully")
    print(user.model_dump())

except ValidationError as e:
    print("FAIL:", e)


# Test 2: Invalid email
print("\nTEST 2: Invalid email")

try:
    user = UserCreate(
        name="Ateeb",
        username="ateeb123",
        email="invalidemail",
        password="Password123"
    )

    print("FAIL: Invalid email was accepted")

except ValidationError:
    print("PASS: Invalid email rejected")


# Test 3: Username too short
print("\nTEST 3: Short username")

try:
    user = UserCreate(
        name="Ateeb",
        username="ab",
        email="ateeb@example.com",
        password="Password123"
    )

    print("FAIL: Short username was accepted")

except ValidationError:
    print("PASS: Short username rejected")


# Test 4: Whitespace-only name
print("\nTEST 4: Whitespace-only name")

try:
    user = UserCreate(
        name="     ",
        username="ateeb123",
        email="ateeb@example.com",
        password="Password123"
    )

    print("FAIL: Whitespace-only name was accepted")

except ValidationError:
    print("PASS: Whitespace-only name rejected")


# Test 5: Password too short
print("\nTEST 5: Short password")

try:
    user = UserCreate(
        name="Ateeb",
        username="ateeb123",
        email="ateeb@example.com",
        password="1234"
    )

    print("FAIL: Short password was accepted")

except ValidationError:
    print("PASS: Short password rejected")

"""Test enum type behavior"""
import enum

class TextChoices(str, enum.Enum):
    FIRST = "first"
    SECOND = "second"

class IntegerChoices(int, enum.Enum):
    ONE = 1
    TWO = 2

# Test TextChoices
val = TextChoices.FIRST
print(f"TextChoices.FIRST:")
print(f"  Type: {type(val)}")
print(f"  isinstance(str): {isinstance(val, str)}")
print(f"  str(val): {str(val)}")
print(f"  val.value: {val.value}")
print(f"  type(str(val)): {type(str(val))}")

# Test IntegerChoices
val2 = IntegerChoices.ONE
print(f"\nIntegerChoices.ONE:")
print(f"  Type: {type(val2)}")
print(f"  isinstance(int): {isinstance(val2, int)}")
print(f"  int(val2): {int(val2)}")
print(f"  val2.value: {val2.value}")
print(f"  type(int(val2)): {type(int(val2))}")

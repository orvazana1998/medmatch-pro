import pytest

from services.accounts import create, manage, validation
from services.demo import Demo, seed
from services.personal import authenticate, rows


def test_registration_and_reset():
    demo = Demo()
    seed(demo)
    c = demo.cursor()
    address = "new@example.org"
    pwd = "new-password1"
    assert validation("wrong", pwd, True)
    assert validation(address, "12345678", True)
    assert create(c, address, pwd, "candidate", False)
    with pytest.raises(ValueError, match="כבר רשומה"):
        create(c, address, pwd, "candidate", False)
    uid = authenticate(c, address, pwd, False, False)[0]
    manage(c, 1, uid, "hospital", False, False, "")
    assert not authenticate(c, address, pwd, False, False)
    manage(c, 1, uid, "hospital", True, False, "updated-password2")
    assert not authenticate(c, address, pwd, False, False)
    assert authenticate(c, address, "updated-password2", False, False)
    assert (
        rows(c, "SELECT kind FROM mm_users WHERE id=%s", (uid,))[0]["kind"]
        == "hospital"
    )
    with pytest.raises(PermissionError):
        manage(c, 1, 1, "candidate", False, False, "")
    with pytest.raises(ValueError):
        seed(object())

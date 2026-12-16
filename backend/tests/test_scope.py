import numpy as np
import pytest

from app.services.scope import Scope, decode


def test_byte_conversion():
    pre = "0,0,3,1,0.5,1,1,0.1,2,100"
    t, y = decode(pre, [92, 102, 112])
    np.testing.assert_allclose(t, [.5, 1, 1.5])
    np.testing.assert_allclose(y, [-1, 0, 1])
    with pytest.raises(ValueError):
        decode(pre, [92])


def test_simulated_capture():
    s = Scope()
    for _ in range(2):
        assert s.call("connect", {"id": -1})["model"] == "模拟"
        for kind in ["正弦", "方波", "三角波", "噪声", "削顶", "交越", "丢失"]:
            f = s.call("read", dict(dual=True, kind=kind, scale=.001))
            assert len(f["y"]) == len(f["x"]) == 1200
            if kind == "正弦":
                assert f["hz"] == pytest.approx(1000, abs=1)
            if kind == "丢失":
                assert f["thd"] is None
        s.call("close", {})
        assert "error" in s.call("read", {})


@pytest.mark.parametrize("error", [TimeoutError("timeout"), OSError("unplugged")])
def test_device_loss(error):
    class Device:
        closed = False

        def query(self, cmd):
            raise error

        def close(self):
            self.closed = True

    s = Scope()
    s.dev = dev = Device()
    s.model = "fixture"
    assert s.call("read", {"dual": False})["lost"]
    assert dev.closed and s.dev is None
    assert s.call("connect", {"id": -1})["model"] == "模拟"

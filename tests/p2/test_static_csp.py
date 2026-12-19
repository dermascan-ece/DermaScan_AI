import base64
import hashlib

from dermascan.static_csp import static_policy


def test_static_hydration_uses_content_hashes_and_blocks_script_attributes(tmp_path):
    script = 'self.__next_f.push([1,"generated fixture"]);'
    (tmp_path / "index.html").write_text(
        "<script>" + script + "</script><script src='/app.js'></script>", encoding="utf-8"
    )
    expected = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    policy = static_policy(tmp_path)
    assert "'sha256-" + expected + "'" in policy
    assert "script-src-attr 'none'" in policy
    assert "'unsafe-inline'" not in policy.split("script-src ", 1)[1].split(";", 1)[0]
    assert "style-src 'self' 'unsafe-inline'" in policy  # Dynamic graph styles require it.


def test_no_build_does_not_weaken_script_policy():
    assert "script-src 'self';" in static_policy(None)

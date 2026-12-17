import os
import time
import pytest
from subprocess import Popen, PIPE, STDOUT, TimeoutExpired
from pathlib import Path
from random import randint

from ru.hse.client.Client import Client


def _wait_server(process, log_path, timeout_s=15):
    deadline = time.monotonic() + timeout_s

    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(log_path.read_text(errors="replace"))

        output = log_path.read_text(errors="replace")

        if "Server is running on http://localhost:7000" in output:
            return

        time.sleep(0.1)

    raise RuntimeError("Server did not start")


class TestServerClientSystem:
    @pytest.fixture(scope="module", autouse=True)
    def server_for_tests(self, tmp_path_factory):
        if os.getenv("SERVER_URL"):
            yield "external-server"
            return

        project_root = Path(__file__).resolve().parents[4]
        server_dir = project_root / "server"
        jar_path = server_dir / "HomeTask04Java.jar"

        log_path = tmp_path_factory.mktemp("server") / "server.log"

        with log_path.open("w") as log:
            process = Popen(
                ["java", "-jar", jar_path.name],
                cwd=str(server_dir),
                stdin=PIPE,
                stdout=log,
                stderr=STDOUT,
                text=True,
            )

            try:
                _wait_server(process, log_path)
                yield "local-server"
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except TimeoutExpired:
                        process.kill()
                        process.wait()

    def setup_method(self):
        self.client = Client(os.getenv("SERVER_URL", "http://localhost:7000"), None)

    def test_client_register_success(self):
        # arrange
        rand_value = randint(0, 2000)
        login = f"loginRegisterCorrect_{rand_value}"

        # act
        account = self.client.register(login, "somePassword")

        # assert
        assert account is not None
        assert account.active_session is not None

        self.client.logout(account)

    def test_client_login_success(self):
        # arrange
        rand_value = randint(0, 2000)
        login = f"loginCorrectForRelogin_{rand_value}"
        account = self.client.register(login, "somePassword")
        self.client.logout(account)

        # act
        account = self.client.login(login, "somePassword")

        # assert
        assert account is not None
        assert account.active_session is not None

        self.client.logout(account)

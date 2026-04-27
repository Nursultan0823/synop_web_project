from pyftpdlib.authorizers import DummyAuthorizer
from pyftpdlib.handlers import FTPHandler
from pyftpdlib.servers import FTPServer


def run_ftp_server():
    authorizer = DummyAuthorizer()

    authorizer.add_user(
        username="testuser",
        password="testpass",
        homedir="test_ftp_data",
        perm="elradfmw",
    )

    handler = FTPHandler
    handler.authorizer = authorizer

    server = FTPServer(("127.0.0.1", 2121), handler)
    print("FTP server started on ftp://127.0.0.1:2121")
    print("login: testuser")
    print("password: testpass")
    server.serve_forever()


if __name__ == "__main__":
    run_ftp_server()
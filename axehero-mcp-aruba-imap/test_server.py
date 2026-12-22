"""Controlli sul server, senza rete: python3 test_server.py"""
import email
import importlib.util
import json
import re
import ssl
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from email.message import EmailMessage
from importlib.machinery import SourceFileLoader
from pathlib import Path
from unittest import mock

SOURCE = Path(__file__).with_name("server.py.template")
loader = SourceFileLoader("server", str(SOURCE))
server = importlib.util.module_from_spec(importlib.util.spec_from_loader("server", loader))
loader.exec_module(server)


class ServerTest(unittest.TestCase):
    def config(self, text):
        file = tempfile.NamedTemporaryFile("w", suffix=".env", encoding="utf-8")
        self.addCleanup(file.close)
        file.write(text)
        file.flush()
        patcher = mock.patch.object(server, "CONFIG_FILE", file.name)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_envsubst_leaves_source_unchanged(self):
        self.assertIsNone(re.search(r"\$[A-Za-z_{]", SOURCE.read_text(encoding="utf-8")))

    def test_password_is_taken_literally(self):
        self.config("# nota\nIMAP_USER=a@b.it\nIMAP_PASSWORD=p=a#s $x\n")
        self.assertEqual(server.credentials(), ("a@b.it", "p=a#s $x"))

    def test_missing_password_is_reported(self):
        self.config("IMAP_USER=a@b.it\nIMAP_PASSWORD=\n")
        self.assertRaisesRegex(ValueError, "mancante", server.credentials)

    def test_imap_certificate_is_verified(self):
        self.config("IMAP_USER=a@b.it\nIMAP_PASSWORD=x\n")
        with mock.patch.object(server.imaplib, "IMAP4_SSL") as imap:
            server.connect()
        context = imap.call_args.kwargs["ssl_context"]
        self.assertEqual((context.verify_mode, context.check_hostname), (ssl.CERT_REQUIRED, True))

    def test_folder_names(self):
        for raw, name in [
            (b'(\\HasNoChildren) "." INBOX.Sent', "INBOX.Sent"),
            (b'(\\HasNoChildren) "/" "Posta inviata"', "Posta inviata"),
            (b'() NIL "a \\"b\\""', 'a "b"'),
            ((b'() "/" {3}', b"abc"), "abc"),
            (None, ""),
        ]:
            self.assertEqual(server.folder_name(raw), name)

    def test_unknown_charset_does_not_fail(self):
        self.assertEqual(server.decode("=?x-inesistente?Q?Ciao?="), "Ciao")
        msg = email.message_from_bytes(b"Content-Type: text/plain; charset=x-inesistente\n\ncorpo")
        self.assertEqual(server.body_text(msg), "corpo")

    def test_html_only_multipart(self):
        msg = EmailMessage()
        msg.set_content("<style>p{}</style><p>Totale:&nbsp;<b>10&euro;</b></p><p>Grazie</p>", subtype="html")
        msg.add_attachment(b"x", maintype="application", subtype="pdf", filename="f.pdf")
        self.assertEqual(server.body_text(msg), "Totale: 10€\nGrazie")

    def test_uid_must_be_a_number(self):
        self.assertRaisesRegex(ValueError, "uid", server.fetch_message, None, "INBOX", "1:*")

    def test_http(self):
        httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)

        def post(body, key="k"):
            request = urllib.request.Request(
                f"http://127.0.0.1:{httpd.server_port}/mcp", json.dumps(body).encode(),
                {"Authorization": f"Bearer {key}"})
            try:
                with urllib.request.urlopen(request, timeout=5) as response:
                    return response.status, response.read()
            except urllib.error.HTTPError as error:
                with error:
                    return error.code, error.read()

        call = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
        with mock.patch.object(server, "API_KEY", "k"):
            self.assertEqual(post(call, "sbagliata")[0], 401)
            self.assertEqual(len(json.loads(post(call)[1])["result"]["tools"]), 4)
            self.assertEqual(post({"jsonrpc": "2.0", "method": "notifications/cancelled"}), (202, b""))
            self.assertEqual(post([call])[0], 400)
        with mock.patch.object(server, "API_KEY", ""):
            self.assertEqual(post(call, "")[0], 401)


if __name__ == "__main__":
    unittest.main()

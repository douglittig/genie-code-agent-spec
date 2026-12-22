"""http.py — chamada HTTP com JSON, só biblioteca padrão.

Toda função que fala com Jira, Git ou Jobs API recebe um `Http`. Nos testes, um
`HttpFalso` devolve respostas gravadas; no Databricks, `Http` faz a chamada real.
O token nunca entra em mensagem de erro nem em log.
"""

import base64
import json
import urllib.error
import urllib.parse
import urllib.request


class ErroHttp(Exception):
    def __init__(self, metodo, url, status, corpo):
        self.status = status
        super().__init__(f"{metodo} {url_sem_query(url)} → HTTP {status}: {corpo[:300]}")


def url_sem_query(url):
    p = urllib.parse.urlsplit(url)
    return f"{p.scheme}://{p.netloc}{p.path}"


class Http:
    """Cliente com uma URL base e um cabeçalho de autenticação fixo."""

    def __init__(self, base, autorizacao, timeout=60):
        self.base = base.rstrip("/")
        self._aut = autorizacao
        self.timeout = timeout

    @classmethod
    def bearer(cls, base, token, **kw):
        return cls(base, f"Bearer {token}", **kw)

    @classmethod
    def basico(cls, base, usuario, senha, **kw):
        cred = base64.b64encode(f"{usuario}:{senha}".encode()).decode()
        return cls(base, f"Basic {cred}", **kw)

    def pede(self, metodo, caminho, params=None, corpo=None):
        url = self.base + caminho
        if params:
            url += "?" + urllib.parse.urlencode({k: v for k, v in params.items() if v is not None}, doseq=True)
        dados = json.dumps(corpo).encode() if corpo is not None else None
        req = urllib.request.Request(url, data=dados, method=metodo, headers={
            "Authorization": self._aut, "Accept": "application/json", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                bruto = r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            raise ErroHttp(metodo, url, e.code, e.read().decode("utf-8", "replace")) from None
        return json.loads(bruto) if bruto.strip() else {}

    def get(self, caminho, params=None):
        return self.pede("GET", caminho, params=params)

    def post(self, caminho, corpo=None, params=None):
        return self.pede("POST", caminho, params=params, corpo=corpo)


class HttpFalso:
    """Respostas gravadas por (método, caminho). Guarda as chamadas para o teste conferir."""

    def __init__(self, respostas):
        self.respostas = respostas
        self.chamadas = []

    def pede(self, metodo, caminho, params=None, corpo=None):
        self.chamadas.append((metodo, caminho, params, corpo))
        r = self.respostas.get((metodo, caminho))
        if r is None:
            raise ErroHttp(metodo, "https://falso" + caminho, 404, "sem resposta gravada")
        return r(params, corpo) if callable(r) else r

    def get(self, caminho, params=None):
        return self.pede("GET", caminho, params=params)

    def post(self, caminho, corpo=None, params=None):
        return self.pede("POST", caminho, params=params, corpo=corpo)


class HttpSdk:
    """Mesmo contrato do `Http`, usando o `WorkspaceClient` do Databricks SDK (já
    autenticado com a identidade do job). Só para a API do próprio workspace. O erro da API
    sai como `ErroHttp`, com o `error_code` do Databricks no lugar do status."""

    def __init__(self, workspace_client):
        self._api = workspace_client.api_client

    def pede(self, metodo, caminho, params=None, corpo=None):
        try:
            return self._api.do(metodo, caminho, query=params, body=corpo) or {}
        except Exception as e:
            # Pelo nome, para o núcleo não importar o SDK: InvalidParameterValue, NotFound… são
            # subclasses de DatabricksError. O resto (rede, bug) segue como veio.
            if "DatabricksError" not in {c.__name__ for c in type(e).__mro__}:
                raise
            raise ErroHttp(metodo, "https://workspace" + caminho, getattr(e, "error_code", None), str(e)) from None

    def get(self, caminho, params=None):
        return self.pede("GET", caminho, params=params)

    def post(self, caminho, corpo=None, params=None):
        return self.pede("POST", caminho, params=params, corpo=corpo)

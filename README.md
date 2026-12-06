# Guess Game com Docker Compose

Implementação do trabalho prático da Unidade 1 sobre o [Guess Game de fams](https://github.com/fams/guess_game), a partir do commit `2c159435e19104f7453e2e6001373ba891487de1`. O frontend usa Node.js 18 no build, e o backend roda com Python 3.12.

## Instalação e execução

1. Instale o Docker Desktop ou o Docker Engine com o plugin Docker Compose v2. No Docker Desktop, use containers Linux. Confirme a instalação com `docker version` e `docker compose version`.
2. Clone este repositório pelo botão **Code** do GitHub e abra um terminal na raiz.
3. Opcionalmente, copie `.env.example` para `.env` para definir versões, porta e credenciais locais.
4. Execute:

   ```bash
   docker compose up -d --build
   docker compose ps
   ```

5. Acesse **[http://localhost:8080](http://localhost:8080)**. Se configurar `HTTP_PORT`, use a porta escolhida. Na interface, crie uma partida, copie o código gerado e use-o para enviar um palpite.

## Arquitetura

| Serviço | Função |
| --- | --- |
| `frontend` | O build multiestágio compila o React com Node.js 18, usando `/api` como base. O NGINX serve o build e encaminha `/api/*` ao Flask, removendo o prefixo. |
| `backend` | Duas réplicas executam a mesma aplicação Flask com Gunicorn na porta interna 5000. Ambas usam o Postgres para acessar as partidas. |
| `db` | Postgres 16. O volume nomeado `postgres_data` mantém o diretório de dados separado do container. |

A rede `web` liga o NGINX ao Flask. A rede interna `database` liga o Flask ao Postgres. Apenas a porta HTTP do NGINX é publicada no host.

O NGINX usa round robin entre os endereços retornados pelo DNS interno do Docker para `backend`. A resolução periódica incorpora alterações de IP quando as réplicas são recriadas. A configuração usa o módulo upstream do NGINX, com suporte a resolução dinâmica a partir da versão 1.27.3. O proxy pode tentar outra réplica em caso de erro de conexão. Uma requisição POST já enviada ao backend segue a política padrão do NGINX para métodos não idempotentes.

Os três serviços usam `restart: unless-stopped`, que reinicia containers cujo processo termina. O backend aguarda o Postgres aceitar conexões antes de iniciar. Se o Postgres cair com o jogo em execução, uma requisição pode falhar ao detectar a conexão perdida. O Gunicorn então substitui o worker para abrir uma nova conexão. O banco e o proxy são instâncias únicas, de modo que a indisponibilidade deles pode interromper o acesso temporariamente.

## Verificação

Os comandos abaixo usam um terminal Bash. No Windows, use Git Bash ou WSL.

```bash
url=http://localhost:8080
curl -fsS "$url/" > /dev/null
for i in 1 2 3 4; do
  curl -fsS -D - -o /dev/null "$url/api/health" | grep -i '^X-Backend-Address:'
done

curl -fsS -H 'Content-Type: application/json' \
  -d '{"password":"abcd"}' "$url/api/create"
```

As chamadas de saúde devem mostrar dois endereços distintos. Copie o `game_id` obtido e use-o no comando abaixo. A resposta esperada é `{"result":"Correct"}`.

```bash
game_id=COLE_O_ID
curl -fsS -H 'Content-Type: application/json' \
  -d '{"guess":"abcd"}' "$url/api/guess/$game_id"
```

Para confirmar a persistência, execute `docker compose down`, suba o projeto novamente com `docker compose up -d` e repita o palpite com o mesmo ID. A opção `down -v` remove o volume e apaga as partidas.

Para observar o balanceamento com uma réplica fora do ar, execute `docker stop "$(docker compose ps -q backend | tail -n 1)"`. Repita a consulta de saúde e restaure a configuração com `docker compose up -d backend`. Para testar a política de reinício com o processo em execução há pelo menos 10 segundos, use `docker compose exec --index 1 backend kill -TERM 1` e verifique a recuperação com `docker compose ps`.

## Atualizações

Edite `.env` e aplique apenas o serviço desejado.

| Componente | Variável de versão | Imagem publicada |
| --- | --- | --- |
| Flask | `BACKEND_VERSION` | Configure `BACKEND_IMAGE` com o nome no registro. |
| React e NGINX | `FRONTEND_VERSION` | Configure `FRONTEND_IMAGE` com o nome no registro. |
| Postgres | `POSTGRES_VERSION` | Use uma tag compatível com o volume existente. |

Para uma imagem publicada, substitua `SERVICO` por `backend`, `frontend` ou `db`:

```bash
docker compose pull SERVICO
docker compose up -d --no-build SERVICO
```

Para gerar uma nova versão local do Flask ou do frontend, ajuste a tag e execute `docker compose up -d --build backend` ou `docker compose up -d --build frontend`. Para atualizar a imagem base do runtime ou do NGINX, ajuste o `FROM` do Dockerfile correspondente antes de gerar a nova imagem. Alterações de versão principal do Postgres exigem backup e migração dos dados. Alterar `POSTGRES_PASSWORD` depois de inicializar o volume exige também atualizar a senha da função no banco. A senha da configuração padrão é destinada ao ambiente local do trabalho.

Para enviar a atividade, use a URL do repositório no GitHub. A URL local acima serve para executar e avaliar o jogo após subir o Compose.

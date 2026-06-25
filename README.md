# URBS.NET — Plataforma de Denúncias Urbanas

Aplicação web full-stack para registro e acompanhamento de problemas urbanos
(buracos, iluminação, lixo, calçadas) em Fortaleza/CE. O cidadão registra uma
denúncia, acompanha o status (pendente → em andamento → resolvido) e visualiza
estatísticas agregadas da cidade.

Projeto desenvolvido como estudo prático de **API REST**, **persistência de dados**
e **integração front-end/back-end**.

> **Status:** projeto de estudo • **Stack:** Python (Flask) · SQLite · HTML/CSS/JS

![Preview do URBS.NET](imagens/preview.png)

---

## Funcionalidades

- Registro de denúncias com título, descrição, categoria e bairro
- Acompanhamento de status: **pendente**, **em andamento**, **resolvido**
- Filtro de denúncias por status
- Painel de estatísticas (total, distribuição por status e por categoria)
- Validação de dados no back-end (campos obrigatórios e categorias válidas)
- Proteção contra injeção de HTML no front-end

---

## Tecnologias

| Camada       | Tecnologia                              |
|--------------|-----------------------------------------|
| Back-end     | Python 3, Flask, Flask-CORS             |
| Banco        | SQLite                                  |
| Front-end    | HTML, CSS, JavaScript (vanilla)         |
| Arquitetura  | API REST + cliente-servidor             |

---

## Como rodar localmente

Pré-requisito: Python 3.10 ou superior instalado.

```bash
# 1. Clone o repositório
git clone https://github.com/SEU-USUARIO/urbs-net.git
cd urbs-net

# 2. (Recomendado) crie um ambiente virtual
python -m venv venv
source venv/bin/activate        # no Windows: venv\Scripts\activate

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Rode a aplicação
python app.py
```

Abra **http://localhost:8080** no navegador. O banco `urbs.db` é criado
automaticamente na primeira execução.

---

## API REST

Base: `/api`

| Método   | Rota                  | Descrição                                  |
|----------|-----------------------|--------------------------------------------|
| `GET`    | `/denuncias`          | Lista denúncias (filtros: `?status=` `?categoria=`) |
| `POST`   | `/denuncias`          | Cria uma nova denúncia                      |
| `GET`    | `/denuncias/<id>`     | Retorna uma denúncia específica             |
| `PUT`    | `/denuncias/<id>`     | Atualiza o status de uma denúncia           |
| `DELETE` | `/denuncias/<id>`     | Remove uma denúncia                         |
| `GET`    | `/stats`              | Estatísticas agregadas                      |

### Exemplo — criar denúncia

```bash
curl -X POST http://localhost:8080/api/denuncias \
  -H "Content-Type: application/json" \
  -d '{
    "titulo": "Buraco na via",
    "descricao": "Buraco fundo perto do cruzamento, risco para motos.",
    "categoria": "buraco",
    "bairro": "Aldeota"
  }'
```

Resposta (`201 Created`):

```json
{
  "id": 1,
  "titulo": "Buraco na via",
  "descricao": "Buraco fundo perto do cruzamento, risco para motos.",
  "categoria": "buraco",
  "bairro": "Aldeota",
  "status": "pendente",
  "data_criacao": "2026-06-24T15:29:27"
}
```

### Categorias aceitas

`buraco` · `iluminacao` · `lixo` · `calcada` · `sinalizacao` · `outro`

---

## Estrutura do projeto

```
urbs-net/
├── app.py              # Back-end Flask: rotas da API + acesso ao SQLite
├── requirements.txt    # Dependências Python
├── .gitignore          # Ignora banco, venv e cache
├── README.md
└── templates/
    └── index.html      # Front-end (servido pelo próprio Flask)
```

---

## Modelo de dados

Tabela única `denuncias`:

| Coluna         | Tipo    | Descrição                              |
|----------------|---------|----------------------------------------|
| `id`           | INTEGER | Chave primária (autoincremento)        |
| `titulo`       | TEXT    | Título curto da denúncia               |
| `descricao`    | TEXT    | Descrição detalhada                    |
| `categoria`    | TEXT    | Tipo do problema                       |
| `bairro`       | TEXT    | Bairro onde ocorre                     |
| `status`       | TEXT    | `pendente` / `em_andamento` / `resolvido` |
| `data_criacao` | TEXT    | Data/hora do registro (ISO 8601)       |

---

## Próximos passos (roadmap de estudo)

- [ ] Adicionar autenticação para a gestão de status (separar cidadão de admin)
- [ ] Incluir localização por mapa (Leaflet.js) com latitude/longitude
- [ ] Containerizar com Docker
- [ ] Publicar em produção na AWS (EC2)
- [ ] Testes automatizados com pytest

---

## Autor

Pedro — estudante de Análise e Desenvolvimento de Sistemas (Unifametro, Fortaleza/CE)
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect, text

from app.db.database import Base, _atualizar_colunas_de_usuario, engine
from app.main import app


@pytest.fixture
def client():
    Base.metadata.drop_all(bind=engine)
    with TestClient(app) as test_client:
        yield test_client
    Base.metadata.drop_all(bind=engine)


def register_and_login(
    client: TestClient, email: str, role: str, name: str
) -> tuple[str, dict]:
    cadastro = client.post(
        "/usuarios",
        json={
            "name": name,
            "email": email,
            "password": "senha123",
            "phone": "(35) 99910-1653",
            "role": role,
        },
    )
    assert cadastro.status_code == 201
    assert cadastro.json()["role"] == role
    assert cadastro.json()["name"] == name

    login = client.post(
        "/usuarios/login",
        json={"email": email, "password": "senha123"},
    )
    assert login.status_code == 200
    return login.json()["accessToken"], login.json()["user"]


def test_checkout_saves_payment_and_seller_can_update_item_status(client: TestClient):
    seller_token, _ = register_and_login(
        client, "brecho@example.com", "seller", "Aconchego Vintage"
    )
    seller_headers = {"Authorization": f"Bearer {seller_token}"}
    product_response = client.post(
        "/produtos",
        headers=seller_headers,
        json={
            "name": "Jaqueta Jeans",
            "category": "Jaquetas",
            "gender": "Feminino",
            "size": "M",
            "color": "Azul",
            "price": 40.94,
            "status": "ativo",
            "emoji": "🧥",
        },
    )
    assert product_response.status_code == 201
    product = product_response.json()

    buyer_token, _ = register_and_login(
        client, "comprador@example.com", "buyer", "Ryan Oliveira"
    )
    buyer_headers = {"Authorization": f"Bearer {buyer_token}"}
    favorite = client.put(
        f"/favoritos/{product['id']}",
        headers=buyer_headers,
    )
    assert favorite.status_code == 204
    assert client.get("/favoritos", headers=buyer_headers).json() == [product["id"]]
    checkout = client.post(
        "/pedidos",
        headers=buyer_headers,
        json={
            "items": [{"productId": product["id"], "size": "M"}],
            "address": "Rua das Flores, 120",
            "city": "Pouso Alegre",
            "payment": "Pix",
        },
    )
    assert checkout.status_code == 201
    order = checkout.json()
    assert order["payment"] == "Pix"
    assert Decimal(str(order["total"])) == Decimal("62.84")
    assert order["items"][0]["shop"] == "Aconchego Vintage"
    assert client.get("/produtos", params={"status": "ativo"}).json() == []
    assert client.delete(
        f"/favoritos/{product['id']}",
        headers=buyer_headers,
    ).status_code == 204

    seller_orders = client.get("/pedidos/vendedor", headers=seller_headers)
    assert seller_orders.status_code == 200
    order_id = seller_orders.json()[0]["id"]
    sent = client.patch(
        f"/pedidos/{order_id}/status",
        headers=seller_headers,
        json={"status": "enviado"},
    )
    assert sent.status_code == 204
    delivered = client.patch(
        f"/pedidos/{order_id}/status",
        headers=seller_headers,
        json={"status": "entregue"},
    )
    assert delivered.status_code == 204
    assert client.get("/pedidos/meus", headers=buyer_headers).json()[0]["status"] == "entregue"
    seller_product = client.get("/produtos/meus", headers=seller_headers).json()[0]
    assert seller_product["status"] == "esgotado"


def test_role_permissions_and_seller_campaign_donation(client: TestClient):
    seller_token, _ = register_and_login(
        client, "seller@example.com", "seller", "Brechó da Ana"
    )
    buyer_token, _ = register_and_login(
        client, "buyer@example.com", "buyer", "Ana Compradora"
    )
    seller_headers = {"Authorization": f"Bearer {seller_token}"}
    buyer_headers = {"Authorization": f"Bearer {buyer_token}"}

    produto = {
        "name": "Vestido Floral",
        "category": "Vestidos",
        "gender": "Feminino",
        "size": "M",
        "color": "Floral",
        "price": 70.99,
    }
    assert client.post("/produtos", headers=buyer_headers, json=produto).status_code == 403
    assert client.get("/favoritos", headers=seller_headers).status_code == 403

    campaigns = client.get("/campanhas")
    assert campaigns.status_code == 200
    campaign = campaigns.json()[0]
    participation = client.put(
        f"/campanhas/{campaign['id']}/participacao",
        headers=seller_headers,
    )
    assert participation.status_code == 200
    assert participation.json()["participating"] is True

    profile_update = client.patch(
        "/loja/me",
        headers=seller_headers,
        json={
            "name": "Brechó da Ana Vintage",
            "about": "Peças selecionadas com carinho.",
            "category": "Roupas femininas",
            "email": "contato@example.com",
            "city": "Pouso Alegre",
            "state": "MG",
            "visible": True,
            "notifyOrders": False,
            "joinCampaigns": True,
        },
    )
    assert profile_update.status_code == 200
    assert profile_update.json()["name"] == "Brechó da Ana Vintage"
    assert profile_update.json()["email"] == "contato@example.com"
    assert profile_update.json()["notifyOrders"] is False

    donation = client.post(
        "/doacoes",
        headers=seller_headers,
        json={"piece": "Casaco de lã M", "campaign": campaign["name"]},
    )
    assert donation.status_code == 201
    assert donation.json()["status"] == "coleta"
    assert donation.json()["campaign"] == campaign["name"]
    assert client.get("/doacoes", headers=buyer_headers).json() == []


def test_public_shop_profile_and_products_hide_private_or_invisible_sellers(
    client: TestClient,
):
    seller_token, seller = register_and_login(
        client, "vitrine@example.com", "seller", "Vitrine Vintage"
    )
    seller_headers = {"Authorization": f"Bearer {seller_token}"}
    product_response = client.post(
        "/produtos",
        headers=seller_headers,
        json={
            "name": "Blusa de tricô",
            "category": "Moletons",
            "gender": "Unissex",
            "size": "M",
            "color": "Creme",
            "price": 55.0,
        },
    )
    assert product_response.status_code == 201
    product = product_response.json()
    assert product["sellerId"] == seller["id"]

    profile_update = client.patch(
        "/loja/me",
        headers=seller_headers,
        json={
            "about": "Peças selecionadas de moda circular.",
            "category": "Moda circular",
            "city": "Pouso Alegre",
            "state": "MG",
            "email": "contato-vitrine@example.com",
            "phone": "(35) 99910-1653",
        },
    )
    assert profile_update.status_code == 200

    public_profile = client.get(f"/lojas/{seller['id']}")
    assert public_profile.status_code == 200
    assert public_profile.json()["name"] == "Vitrine Vintage"
    assert public_profile.json()["about"] == "Peças selecionadas de moda circular."
    assert "email" not in public_profile.json()
    assert "phone" not in public_profile.json()

    public_products = client.get(
        "/produtos",
        params={"sellerId": seller["id"], "status": "ativo"},
    )
    assert public_products.status_code == 200
    assert [item["id"] for item in public_products.json()] == [product["id"]]

    hidden = client.patch(
        "/loja/me",
        headers=seller_headers,
        json={"visible": False},
    )
    assert hidden.status_code == 200
    assert client.get(f"/lojas/{seller['id']}").status_code == 404
    assert client.get(
        "/produtos",
        params={"sellerId": seller["id"]},
    ).json() == []


def test_existing_user_table_migration_preserves_accounts():
    Base.metadata.drop_all(bind=engine)
    with engine.begin() as connection:
        connection.execute(
            text(
                "CREATE TABLE usuarios ("
                "id INTEGER PRIMARY KEY, "
                "nome VARCHAR(120) NOT NULL, "
                "email VARCHAR(180) NOT NULL UNIQUE, "
                "senha_hash VARCHAR(255) NOT NULL, "
                "criado_em DATETIME NOT NULL)"
            )
        )
        connection.execute(
            text(
                "INSERT INTO usuarios (id, nome, email, senha_hash, criado_em) "
                "VALUES (1, 'Conta antiga', 'antiga@example.com', 'hash', '2024-01-01')"
            )
        )

    _atualizar_colunas_de_usuario()

    with engine.connect() as connection:
        columns = {column["name"] for column in inspect(engine).get_columns("usuarios")}
        account = connection.execute(
            text("SELECT nome, papel FROM usuarios WHERE id = 1")
        ).one()
    assert "telefone" in columns
    assert account == ("Conta antiga", "buyer")
    Base.metadata.drop_all(bind=engine)

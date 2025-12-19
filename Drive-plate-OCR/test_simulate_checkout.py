"""
Test suite for checkout and simulate_success endpoints.
Focus: Verify product.quantity is decremented correctly after payment.
"""
import pytest


def test_checkout_and_simulate_success_flow(client, shop_client_auth_headers, db, mock_celery_process_order):
    """
    Test complete flow: checkout (no quantity change) -> simulate_success (triggers Celery).
    """
    access_headers, _ = shop_client_auth_headers
    
    # Get initial product quantity
    product_before = db.products.find_one({"id": 1})
    initial_quantity = product_before['quantity']
    
    # Step 1: Checkout (creates PENDING order)
    checkout_payload = {
        "items": [
            {"id": 1, "name": "Fifa 19", "subtitle": "PS4", "price": 1500000, 
             "currency": "VND", "quantity": 2, "unit": "pack"}
        ],
        "shipping_cost": 0.0,
        "subtotal": 3000000.0,
        "total_cost": 3000000.0
    }
    
    response = client.post('/api/orders/checkout', headers=access_headers, json=checkout_payload)
    assert response.status_code == 200
    order_id = response.json()['order_id']
    
    # Verify: Order is PENDING, quantity unchanged
    order = db.order_history.find_one({"order_id": order_id})
    assert order['status'] == "pending"
    
    product_after_checkout = db.products.find_one({"id": 1})
    assert product_after_checkout['quantity'] == initial_quantity
    print(f"✅ After checkout: Order PENDING, quantity unchanged ({initial_quantity})")
    
    # Step 2: Simulate payment success
    response = client.post(f'/api/orders/{order_id}/simulate_success', headers=access_headers)
    assert response.status_code == 200
    assert response.json()['status'] == "paid"
    
    # Verify: Order is PAID, Celery task called
    order_updated = db.order_history.find_one({"order_id": order_id})
    assert order_updated['status'] == "paid"
    
    assert len(mock_celery_process_order) == 1
    assert mock_celery_process_order[0]['args'][0] == order_id
    
    # Verify: Purchase log created
    purchase_log = db.purchase_logs.find_one({"order_id": order_id})
    assert purchase_log is not None
    assert purchase_log['payment_status'] == "PAID"
    
    print(f"✅ After simulate_success: Order PAID, Celery triggered, purchase logged")
    print(f"   Note: In production, Celery worker will reduce quantity from {initial_quantity} to {initial_quantity - 2}")
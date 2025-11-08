import openpyxl
import random
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from statsmodels.tsa.arima.model import ARIMA
import pandas as pd
import numpy as np

app = Flask(__name__)
app.secret_key = "supersecretkey"


def generate_supermarket_dataset(num_rows):
    product_names = {
        "Apple": "https://cdn.britannica.com/22/187222-050-07B17FB6/apples-on-a-tree-branch.jpg",
        "Banana": "https://m.media-amazon.com/images/I/51er-XN0jFL._AC_UF1000,1000_QL80_.jpg",
        "Milk": "https://dairynutrition.ca/sites/dairynutrition/files/styles/full_width_large/public/shutterstock_4305538_1182x788px_0.jpg?itok=iXDEsfsk",
        "Eggs": "https://cdn.britannica.com/94/151894-050-F72A5317/Brown-eggs.jpg",
        "Rice": "https://static.toiimg.com/thumb/msid-106867601,width-400,resizemode-4/106867601.jpg"
    }
    categories = ["Fruits", "Dairy", "Grains", "Meat", "Health", "Personal Care", "Groceries"]
    suppliers = ["Supplier A", "Supplier B", "Supplier C", "Supplier D", "Supplier E"]

    wb = openpyxl.Workbook()
    sheet = wb.active
    sheet.title = "Inventory"
    headers = ['Product ID', 'Product Name', 'Category', 'Price', 'Quantity in Stock', 'Quantity Sold', 'Total Sales', 'Reorder Level', 'Supplier', 'Last Restocked', 'Next Restock Date', 'Image URL']
    sheet.append(headers)

    products = []  # ✅ Add a list to store product data

    for product_id in range(1, num_rows + 1):
        product_name = random.choice(list(product_names.keys()))
        image_url = product_names[product_name]
        category = random.choice(categories)
        price = round(random.uniform(0.5, 10.0), 2)
        quantity_in_stock = random.randint(20, 200)
        quantity_sold = random.randint(0, 50)
        reorder_level = random.randint(10, 50)
        supplier = random.choice(suppliers)
        last_restocked = (datetime.now() - timedelta(days=random.randint(1, 30))).strftime('%Y-%m-%d')
        next_restock_date = (datetime.strptime(last_restocked, '%Y-%m-%d') + timedelta(days=random.randint(5, 10))).strftime('%Y-%m-%d')
        total_sales = quantity_sold * price

        product_data = [product_id, product_name, category, price, quantity_in_stock, quantity_sold, total_sales, reorder_level, supplier, last_restocked, next_restock_date, image_url]
        products.append(product_data)  # ✅ Store in list
        sheet.append(product_data)

    return wb, products
# ----------------- ARIMA Demand Forecasting -----------------
def forecast_demand(product_id):
    

    sales_data = [random.randint(10, 50) for _ in range(30)]
    sales_series = pd.Series(sales_data)
    model = ARIMA(sales_series, order=(5, 1, 0))
    model_fit = model.fit()
    forecast = model_fit.forecast(steps=7)
    
    return forecast.tolist()



num_rows = 1000
wb, products = generate_supermarket_dataset(num_rows)
output_file = 'synthetic_supermarket_inventory_1000_openpyxl.xlsx'
wb.save(output_file)

# Function to perform demand forecasting using ARIMA
def forecast_demand(product_sales):
    sales_data = pd.Series(product_sales)
    model = ARIMA(sales_data, order=(5, 1, 0))
    model_fit = model.fit()
    forecast = model_fit.forecast(steps=7)
    return forecast.tolist()


@app.route('/id')
@app.route('/') 
def index():
    return render_template('pindex.html', products=products)

@app.route('/product/<int:product_id>')

def product_details(product_id):
    product = next((p for p in products if p[0] == product_id), None)
    if product:
        product_sales = [random.randint(0, 50) for _ in range(30)]
        forecast = forecast_demand(product_sales)
        return render_template('product_details.html', product=product, forecast=forecast)
    else:
        return f"Product with ID {product_id} not found."

if __name__ == '__main__':
    app.run(debug=True, port=5001)


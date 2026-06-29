import os

import requests
from flask import Flask, flash, redirect, render_template, request, url_for

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-key")

# DNS nội bộ K8s: frontend gọi backend qua Service name, không qua trình duyệt
BACKEND_URL = os.getenv("BACKEND_URL", "http://backend-service:8000")
PHONES_API = f"{BACKEND_URL}/api/phones"


def api_get(path=""):
    url = f"{PHONES_API}{path}"
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    return resp.json()


def api_post(data):
    resp = requests.post(PHONES_API, json=data, timeout=10)
    resp.raise_for_status()
    return resp.json()


def api_put(phone_id, data):
    url = f"{PHONES_API}/{phone_id}"
    resp = requests.put(url, json=data, timeout=10)
    resp.raise_for_status()
    return resp.json()


def api_delete(phone_id):
    url = f"{PHONES_API}/{phone_id}"
    resp = requests.delete(url, timeout=10)
    resp.raise_for_status()


@app.route("/healthz")
def healthz():
    return {"status": "ok"}, 200


@app.route("/")
def index():
    try:
        phones = api_get()
    except requests.RequestException as exc:
        flash(f"Không thể tải danh sách: {exc}", "danger")
        phones = []
    return render_template("index.html", phones=phones)


@app.route("/add", methods=["GET", "POST"])
def add_phone():
    if request.method == "POST":
        data = {
            "name": request.form["name"],
            "brand": request.form["brand"],
            "price": float(request.form["price"]),
            "stock": int(request.form["stock"]),
        }
        try:
            api_post(data)
            flash("Thêm điện thoại thành công.", "success")
            return redirect(url_for("index"))
        except requests.RequestException as exc:
            flash(f"Lỗi khi thêm: {exc}", "danger")
    return render_template("form.html", phone=None, action="add")


@app.route("/edit/<int:phone_id>", methods=["GET", "POST"])
def edit_phone(phone_id):
    if request.method == "POST":
        data = {
            "name": request.form["name"],
            "brand": request.form["brand"],
            "price": float(request.form["price"]),
            "stock": int(request.form["stock"]),
        }
        try:
            api_put(phone_id, data)
            flash("Cập nhật thành công.", "success")
            return redirect(url_for("index"))
        except requests.RequestException as exc:
            flash(f"Lỗi khi cập nhật: {exc}", "danger")

    try:
        phone = api_get(f"/{phone_id}")
    except requests.RequestException as exc:
        flash(f"Không tìm thấy điện thoại: {exc}", "danger")
        return redirect(url_for("index"))

    return render_template("form.html", phone=phone, action="edit")


@app.route("/delete/<int:phone_id>", methods=["POST"])
def delete_phone(phone_id):
    try:
        api_delete(phone_id)
        flash("Đã xóa điện thoại.", "success")
    except requests.RequestException as exc:
        flash(f"Lỗi khi xóa: {exc}", "danger")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)

from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
import os
# Pastikan run_simulation mengembalikan dictionary yang sesuai
from simulate import run_simulation 

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})

BASEROW_TOKEN    = os.environ.get("BASEROW_TOKEN", "")
BASEROW_TABLE_ID = os.environ.get("BASEROW_TABLE_ID", "")

@app.route("/")
def home():
    return jsonify({"status": "ok", "pesan": "Dynamic Pricing API aktif"})

@app.route("/simulate", methods=["POST"])
def simulate():
    try:
        # 1. Ambil data dari Hoppscotch (tetap gunakan underscore)
        data = request.get_json(force=True)
        if not data:
            return jsonify({"error": "Body kosong. Kirim data JSON."}), 400

        # 2. Validasi field wajib dari Hoppscotch
        required_fields = ["biaya_produksi", "harga_awal", "demand_awal", "elastisitas"]
        for field in required_fields:
            if field not in data:
                return jsonify({"error": f"Field '{field}' wajib diisi."}), 400

        biaya       = float(data["biaya_produksi"])
        harga_awal  = float(data["harga_awal"])
        demand_awal = float(data["demand_awal"])
        elastisitas = float(data["elastisitas"])
        nama_produk = str(data.get("nama_produk", "Produk"))

        # 3. Jalankan simulasi
        hasil = run_simulation(biaya, harga_awal, demand_awal, elastisitas)

        # 4. Kirim ke Baserow
        if BASEROW_TOKEN and BASEROW_TABLE_ID:
            # Kita kirim 'hasil' langsung agar bisa dibongkar di fungsi simpan
            _simpan_baserow(nama_produk, biaya, harga_awal, demand_awal, elastisitas, hasil)

        return jsonify({"sukses": True, "nama_produk": nama_produk, "hasil": hasil})

    except ValueError as e:
        return jsonify({"error": f"Format angka tidak valid: {str(e)}"}), 400
    except Exception as e:
        return jsonify({"error": f"Kesalahan server: {str(e)}"}), 500

def _simpan_baserow(nama, biaya, harga_awal, demand_awal, elastisitas, hasil):
    # Sesuaikan pengambilan data dari dictionary 'hasil'
    # Jika run_simulation mengembalikan {'rekomendasi': {...}}, maka:
    rek = hasil.get("rekomendasi", {})
    
    payload = {
        "Nama Produk":            nama,
        "Biaya Produksi":         biaya,
        "Harga Awal":             harga_awal,
        "Demand Awal":            demand_awal,
        "Elastisitas":            elastisitas,
        "Harga Optimal":          rek.get("harga_optimal", 0),
        "Profit Maksimal":        rek.get("profit_maksimal", 0),
        "Peningkatan Profit (%)": rek.get("peningkatan_profit_persen", 0)
    }

    try:
        url = f"https://api.baserow.io/api/database/rows/table/{BASEROW_TABLE_ID}/?user_field_names=true"
        res = requests.post(
            url,
            headers={
                "Authorization": f"Token {BASEROW_TOKEN}",
                "Content-Type": "application/json"
            },
            json=payload,
            timeout=10
        )
        # Jika ingin melihat error Baserow di log Vercel:
        if res.status_code != 200:
            print(f"Baserow Error: {res.text}")
    except Exception as e:
        print(f"Gagal koneksi ke Baserow: {str(e)}")

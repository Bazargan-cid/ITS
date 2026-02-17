import requests
import json

# --- KONFIGURASI TARGET ---
# Pastikan its.py jalan di terminal sebelah
url = "http://127.0.0.1:8000/predict"

# --- INPUT DATA PELANGGAN (Ubah angka di sini untuk tes) ---
data = {
    "CreditScore": 650,      # Skor kredit (300-850)
    "Age": 45,               # Umur (Coba ganti jadi 60 untuk melihat risiko tinggi)
    "Tenure": 5,             # Lama langganan (tahun)
    "Balance": 50000,        # Saldo rekening
    "NumOfProducts": 1,      # Jumlah produk
    "HasCrCard": 1,          # 1 = Punya, 0 = Tidak
    "IsActiveMember": 0,     # 1 = Aktif, 0 = Pasif (Member pasif biasanya berisiko)
    "EstimatedSalary": 75000 # Gaji tahunan
}

print(f"\n--- 📡 MENGIRIM DATA KE API... ---")

try:
    # Mengirim data ke its.py
    response = requests.post(url, json=data)
    
    if response.status_code == 200:
        hasil = response.json()
        
        print("\n" + "="*50)
        print("          📊 HASIL PREDIKSI CHURN          ")
        print("="*50)
        
        # 1. Tampilkan Status (Merah/Hijau Logika Sederhana)
        if hasil['churn_prediction'] == 1:
            status = "⚠️  BERISIKO CHURN (AKAN KELUAR)"
        else:
            status = "✅  LOYAL (AMAN)"
            
        print(f"Status      : {status}")
        print(f"Probabilitas: {hasil['probability']*100:.1f}% kemungkinan churn")
        
        # 2. Tampilkan Analisis AI
        print("\n" + "-" * 50)
        print("🤖 ANALISIS AI (CLAUDE HAIKU 4.5):")
        print("-" * 50)
        # Membersihkan teks agar rapi
        insight = hasil.get('ai_insights', 'Tidak ada insight').replace("\\n", "\n")
        print(insight)
        print("-" * 50 + "\n")
        
    else:
        print(f"❌ Error dari server: Status {response.status_code}")
        print(response.text)

except Exception as e:
    print(f"\n❌ Gagal terhubung ke server.")
    print(f"Pastikan kamu sudah menjalankan 'python its.py' di terminal lain!")
    print(f"Error detail: {e}")
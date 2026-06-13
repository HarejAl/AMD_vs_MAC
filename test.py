# -*- coding: utf-8 -*-
import os
import sys
import time
import json
import random
import platform
import threading
from concurrent.futures import ProcessPoolExecutor

# Verifico la presenza di psutil per il tracciamento della CPU
try:
    import psutil
except ImportError:
    print("\n[ERRORE] Il modulo 'psutil' è richiesto per tracciare il consumo della CPU.")
    print("Per installarlo, esegui il seguente comando nel terminale:")
    print("   pip install psutil")
    print("\nInstalla il modulo e riavvia lo script.\n")
    sys.exit(1)

# =====================================================================
# CONFIGURAZIONE DEI PARAMETRI (HARDCODED PER COERENZA)
# Modifica questi valori prima di inviare lo script al tuo collega.
# =====================================================================
TEST1_MAX_PRIMES = int(5e7)   # Fino a quale numero calcolare i primi
TEST2_ARRAY_SIZE = int(2e7)   # Lunghezza dei 40 vettori da ordinare
TEST3_MANDEL_ITER = int(5e3)      # Iterazioni massime per il rendering di Mandelbrot
# =====================================================================

# =====================================================================
# CHUNKS & WORKERS PER I 3 TEST BENCHMARK
# =====================================================================

def is_prime(n):
    if n < 2:
        return False
    for i in range(2, int(n**0.5) + 1):
        if n % i == 0:
            return False
    return True

def prime_worker(args):
    start, end = args
    count = 0
    for n in range(start, end):
        if is_prime(n):
            count += 1
    return count

def sort_worker(size):
    random.seed(time.time_ns() % 2**32)
    data = [random.random() for _ in range(size)]
    data.sort()
    return len(data)

def mandelbrot_worker(args):
    start_row, end_row, width, height, max_iter = args
    count = 0
    for y in range(start_row, end_row):
        for x in range(width):
            c = complex(-2.0 + 3.0 * x / width, -1.5 + 3.0 * y / height)
            z = 0.0j
            iterations = 0
            while z.real*z.real + z.imag*z.imag <= 4.0 and iterations < max_iter:
                z = z*z + c
                iterations += 1
            if iterations == max_iter:
                count += 1
    return count

# =====================================================================
# MONITOR DELLA CPU
# =====================================================================
class CPUMonitor(threading.Thread):
    def __init__(self, interval=0.05):
        super().__init__()
        self.interval = interval
        self.samples = []
        self._stop_event = threading.Event()

    def stop(self):
        self._stop_event.set()

    def run(self):
        psutil.cpu_percent(interval=None)
        while not self._stop_event.is_set():
            self.samples.append(psutil.cpu_percent(interval=None))
            time.sleep(self.interval)

    def get_metrics(self):
        if not self.samples:
            return 0.0, 0.0
        valid_samples = [s for s in self.samples if s > 0.0]
        if not valid_samples:
            valid_samples = self.samples
        avg_cpu = sum(valid_samples) / len(valid_samples)
        max_cpu = max(valid_samples)
        return round(avg_cpu, 1), round(max_cpu, 1)

# =====================================================================
# GESTIONE SALVATAGGIO
# =====================================================================
def save_results(results, filename):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=4, ensure_ascii=False)

# =====================================================================
# FUNZIONE PRINCIPALE DI ESECUZIONE
# =====================================================================
def run_benchmark():
    print("="*60)
    print("        CROSS-PLATFORM MULTI-CORE CPU BENCHMARK        ")
    print("="*60)
    
    detected_os = platform.system()
    detected_cores = os.cpu_count()
    
    print(f"Sistema Operativo Rilevato: {detected_os}")
    print(f"Core Logici Rilevati:       {detected_cores}")
    
    # 1. Scelta del nome macchina (che diventerà il nome del file)
    print("\nInserisci un nome identificativo per questa configurazione.")
    machine_name = input("Nome Macchina (es. AMD_Ryzen_5900X): ").strip().replace(" ", "_")
    if not machine_name:
        machine_name = f"Machine_{int(time.time())}"
        
    db_file = f"{machine_name}.json"

    # I parametri sono ora presi direttamente dalla configurazione in cima
    total_range = TEST1_MAX_PRIMES
    array_size = TEST2_ARRAY_SIZE
    max_iter = TEST3_MANDEL_ITER

    print(f"\nAvvio del benchmark per: {machine_name}. Sfruttamento totale dei {detected_cores} core.")
    print("Non toccare il computer durante il test...\n")
    
    test_results = {}

    # --- TEST 1 ---
    print(f"-> Test 1: Calcolo Numeri Primi (Fino a {total_range:,})...")
    chunk_size = max(10000, total_range // (detected_cores * 4))
    chunks = [(i, min(i + chunk_size, total_range)) for i in range(1, total_range, chunk_size)]
    
    monitor = CPUMonitor()
    monitor.start()
    start_time = time.time()
    
    with ProcessPoolExecutor(max_workers=detected_cores) as executor:
        list(executor.map(prime_worker, chunks))
        
    end_time = time.time()
    monitor.stop()
    monitor.join()
    
    t1_time = end_time - start_time
    t1_avg, t1_max = monitor.get_metrics()
    test_results["Calcolo Numeri Primi"] = {"tempo_sec": t1_time, "cpu_media": t1_avg, "cpu_max": t1_max}
    print(f"   Fatto! Tempo: {t1_time:.3f}s | CPU Media: {t1_avg}% | CPU Max: {t1_max}%\n")

    # --- TEST 2 ---
    num_arrays = 40
    print(f"-> Test 2: Ordinamento (40 vettori da {array_size:,} elementi)...")
    sizes = [array_size] * num_arrays
    
    monitor = CPUMonitor()
    monitor.start()
    start_time = time.time()
    
    with ProcessPoolExecutor(max_workers=detected_cores) as executor:
        list(executor.map(sort_worker, sizes))
        
    end_time = time.time()
    monitor.stop()
    monitor.join()
    
    t2_time = end_time - start_time
    t2_avg, t2_max = monitor.get_metrics()
    test_results["Ordinamento Vettori"] = {"tempo_sec": t2_time, "cpu_media": t2_avg, "cpu_max": t2_max}
    print(f"   Fatto! Tempo: {t2_time:.3f}s | CPU Media: {t2_avg}% | CPU Max: {t2_max}%\n")

    # --- TEST 3 ---
    print(f"-> Test 3: Rendering Mandelbrot (Iterazioni: {max_iter})...")
    width, height = 1200, 1200
    row_chunks_size = max(2, height // (detected_cores * 2))
    mandel_chunks = []
    for y in range(0, height, row_chunks_size):
        mandel_chunks.append((y, min(y + row_chunks_size, height), width, height, max_iter))
        
    monitor = CPUMonitor()
    monitor.start()
    start_time = time.time()
    
    with ProcessPoolExecutor(max_workers=detected_cores) as executor:
        list(executor.map(mandelbrot_worker, mandel_chunks))
        
    end_time = time.time()
    monitor.stop()
    monitor.join()
    
    t3_time = end_time - start_time
    t3_avg, t3_max = monitor.get_metrics()
    test_results["Matematica Mandelbrot"] = {"tempo_sec": t3_time, "cpu_media": t3_avg, "cpu_max": t3_max}
    print(f"   Fatto! Tempo: {t3_time:.3f}s | CPU Media: {t3_avg}% | CPU Max: {t3_max}%\n")

    # -----------------------------------------------------------------
    # SALVATAGGIO DEI DATI NEL NUOVO FILE JSON
    # -----------------------------------------------------------------
    data_to_save = {
        machine_name: {
            "os": detected_os,
            "cores": detected_cores,
            "timestamp": time.time(),
            "tests": test_results
        }
    }
    save_results(data_to_save, db_file)
    print("="*60)
    print(f"✅ Benchmark completato! Risultati salvati in '{db_file}'.")
    print("Metti questo file nella stessa cartella dei file del tuo amico e avvia compare.py!")

if __name__ == "__main__":
    run_benchmark()
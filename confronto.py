# -*- coding: utf-8 -*-
import json
import os
import glob
import sys

try:
    import matplotlib.pyplot as plt
    import numpy as np
except ImportError:
    print("\n[ERRORE] Per generare i grafici sono necessarie le librerie 'matplotlib' e 'numpy'.")
    print("Installale eseguendo: pip install matplotlib numpy")
    sys.exit(1)

def load_all_data():
    """
    Legge tutti i file .json nella cartella corrente cercando i risultati del benchmark.
    Se hai due file separati (es. amd.json e mac.json), li unirà per il confronto.
    """
    combined_data = {}
    json_files = glob.glob("*.json")
    
    for file in json_files:
        try:
            with open(file, "r", encoding="utf-8") as f:
                data = json.load(f)
                # Verifica che abbia la struttura attesa (chiavi come nomi di macchine e dict interni)
                for machine_name, info in data.items():
                    if "tests" in info and "os" in info:
                        # Gestisci eventuali duplicati aggiungendo un suffisso
                        if machine_name in combined_data:
                            machine_name = f"{machine_name}_{file}"
                        combined_data[machine_name] = info
        except Exception as e:
            print(f"Impossibile leggere {file}: {e}")
            
    return combined_data

def plot_execution_times(data):
    machines = list(data.keys())
    # Prende i nomi dei test dalla prima macchina disponibile
    tests = list(data[machines[0]]["tests"].keys())
    
    x = np.arange(len(tests))
    width = 0.8 / len(machines)
    
    fig, ax = plt.subplots(figsize=(12, 7))
    
    # Palette colori automatica
    colors = plt.cm.get_cmap('tab10', len(machines))
    
    for i, machine in enumerate(machines):
        times = [data[machine]["tests"][test]["tempo_sec"] for test in tests]
        offset = x + i * width - width * (len(machines) - 1) / 2
        
        bars = ax.bar(offset, times, width, label=f"{machine} ({data[machine].get('cores', '?')} Core)", color=colors(i), edgecolor='black')
        
        # Aggiunge i valori testuali sopra le barre
        for bar in bars:
            yval = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2, yval + (max(times)*0.02), f"{yval:.1f}s", ha='center', va='bottom', fontsize=9, fontweight='bold')

    ax.set_ylabel('Tempo di Esecuzione (Secondi) - [Minore è Meglio]', fontsize=12, fontweight='bold')
    ax.set_title('Confronto Prestazioni CPU: Tempo di Completamento', fontsize=16, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(tests, fontsize=11)
    ax.legend(fontsize=11)
    
    # Griglia di sfondo per una migliore leggibilità
    ax.grid(axis='y', linestyle='--', alpha=0.7)
    
    plt.tight_layout()
    output_file = 'confronto_tempi.png'
    plt.savefig(output_file, dpi=300)
    print(f"[SUCCESS] Grafico dei tempi di esecuzione salvato in '{output_file}'")

def plot_cpu_usage(data):
    machines = list(data.keys())
    tests = list(data[machines[0]]["tests"].keys())
    
    x = np.arange(len(tests))
    width = 0.8 / len(machines)
    
    fig, ax = plt.subplots(figsize=(12, 7))
    colors = plt.cm.get_cmap('Set2', len(machines))
    
    for i, machine in enumerate(machines):
        # Usiamo l'utilizzo CPU medio per il grafico
        cpu_avg = [data[machine]["tests"][test]["cpu_media"] for test in tests]
        offset = x + i * width - width * (len(machines) - 1) / 2
        
        bars = ax.bar(offset, cpu_avg, width, label=f"{machine}", color=colors(i), edgecolor='black')
        
        # Etichette sopra le barre
        for bar in bars:
            yval = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2, yval + 1, f"{yval}%", ha='center', va='bottom', fontsize=9)

    ax.set_ylabel('Utilizzo Medio CPU (%)', fontsize=12, fontweight='bold')
    ax.set_title('Confronto Stress CPU: Utilizzo Medio durante i Test', fontsize=16, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(tests, fontsize=11)
    ax.legend(fontsize=11)
    ax.set_ylim(0, 110) # CPU fino al 100% (con un po' di margine)
    ax.grid(axis='y', linestyle='--', alpha=0.7)
    
    plt.tight_layout()
    output_file = 'confronto_cpu.png'
    plt.savefig(output_file, dpi=300)
    print(f"[SUCCESS] Grafico dell'utilizzo CPU salvato in '{output_file}'")

if __name__ == "__main__":
    print("="*60)
    print("      ANALIZZATORE E COMPARATORE BENCHMARK CPU")
    print("="*60)
    
    data = load_all_data()
    
    if len(data) < 2:
        print("\n[ATTENZIONE] Ho trovato dati per meno di 2 macchine.")
        print("Assicurati di avere i file .json di entrambi i computer in questa stessa cartella.")
        print(f"Macchine trovate: {list(data.keys()) if data else 'Nessuna'}\n")
    else:
        print(f"\nTrovati dati per {len(data)} macchine: {', '.join(data.keys())}")
        print("Generazione dei grafici comparativi in corso...\n")
        
        plot_execution_times(data)
        plot_cpu_usage(data)
        
        print("\nElaborazione completata! Apri le immagini generate per vedere chi ha vinto! 🏆")
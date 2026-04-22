import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime

# --- CONFIGURATION ---
st.set_page_config(page_title="AgriData Cameroon", layout="wide")

# --- BASE DE DONNÉES ---
conn = sqlite3.connect('agri_data_cm.db', check_same_thread=False)
c = conn.cursor()

def init_db():
    c.execute('''CREATE TABLE IF NOT EXISTS agriculteurs 
                 (telephone TEXT PRIMARY KEY, nom TEXT, region TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS productions 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, telephone TEXT, 
                  culture TEXT, quantite REAL, periode TEXT, date_saisie TEXT)''')
    conn.commit()

init_db()

# --- RÉFÉRENTIELS ---
regions_cm = ["Adamaoua", "Centre", "Est", "Extrême-Nord", "Littoral", "Nord", "Nord-Ouest", "Ouest", "Sud", "Sud-Ouest"]
# On ajoute "Autre..." à la fin de la liste
cultures_liste = ["Maïs", "Manioc", "Cacao", "Café", "Banane-Plantain", "Pomme de terre", "Riz", "Oignon", "Tomate", "Autre..."]

# --- BARRE LATÉRALE : SAISIE ---
st.sidebar.header("📥 Enregistrement")
phone = st.sidebar.text_input("Téléphone de l'agriculteur")

if phone:
    c.execute("SELECT nom, region FROM agriculteurs WHERE telephone = ?", (phone,))
    user = c.fetchone()
    
    if user:
        nom, region = user[0], user[1]
        st.sidebar.success(f"Connecté : **{nom}**")
    else:
        st.sidebar.info("Nouveau profil")
        nom = st.sidebar.text_input("Nom complet")
        region = st.sidebar.selectbox("Région", regions_cm)
        if st.sidebar.button("Créer le compte"):
            if nom and phone:
                c.execute("INSERT INTO agriculteurs VALUES (?, ?, ?)", (phone, nom, region))
                conn.commit()
                st.rerun()

    if user or (nom and region):
        st.sidebar.divider()
        st.sidebar.subheader("Nouvelle Récolte")
        
        # Choix de la culture
        choix_culture = st.sidebar.selectbox("Culture", cultures_liste)
        
        # Si "Autre..." est sélectionné, on affiche un champ de texte libre
        if choix_culture == "Autre...":
            culture_finale = st.sidebar.text_input("Précisez le nom de la culture")
        else:
            culture_finale = choix_culture
            
        qte = st.sidebar.number_input("Quantité (Tonnes)", min_value=0.0, step=0.1)
        per = st.sidebar.selectbox("Période", ["Jan-Mar", "Avr-Juin", "Juil-Sept", "Oct-Déc"])
        
        if st.sidebar.button("Enregistrer"):
            if culture_finale and qte > 0:
                dt = datetime.now().strftime("%Y-%m-%d %H:%M")
                c.execute("INSERT INTO productions (telephone, culture, quantite, periode, date_saisie) VALUES (?, ?, ?, ?, ?)",
                          (phone, culture_finale, qte, per, dt))
                conn.commit()
                st.sidebar.success(f"Récolte de {culture_finale} enregistrée !")
                st.rerun()
            else:
                st.sidebar.error("Veuillez remplir le nom de la culture et la quantité.")

# --- ZONE PRINCIPALE : ANALYSE ---
st.title("🌾 AgriData Cameroon")

query = "SELECT p.id, a.nom, a.region, p.culture, p.quantite, p.periode, p.date_saisie FROM productions p JOIN agriculteurs a ON p.telephone = a.telephone"
df = pd.read_sql_query(query, conn)

if not df.empty:
    # FILTRES (Ici, on récupère dynamiquement toutes les cultures présentes en base)
    cultures_en_base = sorted(df['culture'].unique())
    
    col_f1, col_f2 = st.columns(2)
    with col_f1: f_reg = st.multiselect("Régions", regions_cm, default=regions_cm)
    with col_f2: f_cult = st.multiselect("Cultures", cultures_en_base, default=cultures_en_base)
    
    df_f = df[(df['region'].isin(f_reg)) & (df['culture'].isin(f_cult))]

    # STATS
    c1, c2, c3 = st.columns(3)
    c1.metric("Total", f"{df_f['quantite'].sum():.1f} T")
    if not df_f.empty:
        c2.metric("Moyenne", f"{df_f['quantite'].mean():.1f} T")
    c3.metric("Entrées", len(df_f))

    # GRAPHIQUES
    st.subheader("📊 Visualisation")
    tab1, tab2 = st.tabs(["Production par Culture", "Répartition Régionale"])
    with tab1: 
        st.bar_chart(df_f.groupby('culture')['quantite'].sum())
    with tab2: 
        if not df_f.empty:
            pivot = df_f.pivot_table(index='culture', columns='region', values='quantite', aggfunc='sum').fillna(0)
            st.bar_chart(pivot)

    # GESTION / SUPPRESSION
    st.divider()
    with st.expander("🛠️ GESTION DES DONNÉES (Supprimer une erreur)"):
        st.dataframe(df_f[['id', 'nom', 'culture', 'quantite', 'date_saisie']], use_container_width=True)
        id_del = st.number_input("Entrez l'ID à supprimer", min_value=0, step=1)
        if st.button("❌ Supprimer cette ligne"):
            c.execute("DELETE FROM productions WHERE id = ?", (id_del,))
            conn.commit()
            st.success(f"ID {id_del} supprimé !")
            st.rerun()
else:
    st.info("Saisissez des données dans la barre latérale pour voir les analyses.")
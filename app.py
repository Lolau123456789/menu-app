import streamlit as st
import gspread
from oauth2client.service_account import ServiceAccountCredentials
import pandas as pd
import random
from datetime import datetime

# --- Configuration de la page ---
st.set_page_config(page_title="Générateur de Menus", layout="wide")

# --- Connexion Google Sheets ---
def get_google_sheet_client():
    # Utilise les secrets de Streamlit (marche en local et sur le cloud)
    creds_dict = st.secrets["gcp_service_account"]
    scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, scope)
    client = gspread.authorize(creds)
    return client

# Fonction pour charger les données
@st.cache_data(ttl=60) # Cache les données pour 60 secondes pour éviter trop d'appels API
def load_data(sheet_url):
    client = get_google_sheet_client()
    sh = client.open_by_url(sheet_url)
    
    # Onglet Plats
    worksheet_plats = sh.worksheet("Plats") # Assurez-vous que l'onglet s'appelle bien "Plats"
    data = worksheet_plats.get_all_records()
    df_plats = pd.DataFrame(data)
    
    return df_plats, sh

# --- Interface Utilisateur ---
st.title("??? Générateur de Menus Hebdomadaire")

# URL de votre Google Sheet (à remplacer par la vôtre)
SHEET_URL = "VOTRE_URL_GOOGLE_SHEET_ICI" 

try:
    df_plats, sh = load_data(SHEET_URL)
    
    # Sidebar pour les actions
    with st.sidebar:
        st.header("Options")
        nb_semaines = st.slider("Nombre de semaines", 1, 4, 1)
        
        if st.button("Générer un nouveau menu aléatoire"):
            # Logique de génération simple
            jours = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
            repas_types = ["Midi", "Soir"]
            
            nouveau_menu = []
            plats_dispos = df_plats['Nom du plat'].tolist() # Adaptez 'Nom du plat' au nom exact de votre colonne
            
            for sem in range(nb_semaines):
                for jour in jours:
                    for repas in repas_types:
                        plat_choisi = random.choice(plats_dispos)
                        nouveau_menu.append({
                            "Semaine": sem + 1,
                            "Jour": jour,
                            "Repas": repas,
                            "Plat": plat_choisi
                        })
            
            st.session_state['menu_genere'] = pd.DataFrame(nouveau_menu)
            st.success("Nouveau menu généré !")

    # Affichage et Modification du Menu
    if 'menu_genere' not in st.session_state:
        st.info("Cliquez sur 'Générer' pour commencer ou chargez l'historique.")
    else:
        st.subheader("Menu Actuel")
        
        # Éditeur de données interactif (nouveauté Streamlit !)
        edited_df = st.data_editor(
            st.session_state['menu_genere'],
            num_rows="dynamic",
            use_container_width=True,
            column_config={
                "Plat": st.column_config.SelectboxColumn(
                    "Plat",
                    help="Choisissez un plat",
                    width="medium",
                    options=df_plats['Nom du plat'].unique(), # Liste déroulante avec vos plats
                    required=True,
                )
            }
        )
        
        # Bouton de Sauvegarde
        if st.button("?? Sauvegarder dans l'Historique"):
            try:
                # Vérifier si l'onglet Historique existe, sinon le créer
                try:
                    ws_hist = sh.worksheet("Historique")
                except:
                    ws_hist = sh.add_worksheet(title="Historique", rows=1000, cols=10)
                    ws_hist.append_row(["Date", "Semaine", "Jour", "Repas", "Plat"])
                
                # Préparer les données
                date_now = datetime.now().strftime("%Y-%m-%d %H:%M")
                rows_to_add = []
                for index, row in edited_df.iterrows():
                    rows_to_add.append([date_now, row['Semaine'], row['Jour'], row['Repas'], row['Plat']])
                
                # Ajouter à la suite
                ws_hist.append_rows(rows_to_add)
                st.success("Menu sauvegardé dans l'onglet 'Historique' de votre Sheet !")
                
            except Exception as e:
                st.error(f"Erreur lors de la sauvegarde : {e}")

except Exception as e:
    st.error(f"Erreur de connexion ou de lecture du fichier : {e}")
    st.warning("Vérifiez l'URL du Sheet, le nom des onglets ('Plats') et les secrets.")


import pandas as pd
import numpy as np
import os
from datetime import datetime
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
import sqlite3
import io
import logging

# Configuration du logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Configuration tirée de extract.py
SCOPES = ['https://www.googleapis.com/auth/drive']
SERVICE_ACCOUNT_FILE = "massive-glyph-323908-5809907c52ef.json"
DATA_DIR = "data"
RAW_DATA_DIR = os.path.join(DATA_DIR, "raw_data")
CLIENTS_FOLDER_ID ="10VGFCz960wmSpKnN_3erxS89wNvKpEGZ" 

def connect_to_drive():
    """
    Établit une connexion à Google Drive.
    """
    logger.info("Connexion à Google Drive...")
    if not os.path.exists(SERVICE_ACCOUNT_FILE):
        logger.error(f"Le fichier de credentials {SERVICE_ACCOUNT_FILE} n'existe pas")
        raise FileNotFoundError(f"Le fichier de credentials {SERVICE_ACCOUNT_FILE} n'existe pas")
    creds = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE, scopes=SCOPES)
    service = build('drive', 'v3', credentials=creds)
    logger.info("Connexion à Google Drive réussie")
    return service

def extract_clients(date: datetime, service=connect_to_drive()):
    """
    Extrait le fichier clients depuis Google Drive pour une date donnée.
    """
    filename = f"clients_{date.strftime('%Y-%m-%d')}.csv"
    logger.info(f"Recherche du fichier : {filename}")

    if CLIENTS_FOLDER_ID:
        query = f"'{CLIENTS_FOLDER_ID}' in parents and name='{filename}' and mimeType!='application/vnd.google-apps.folder'"
    else:
        query = f"name='{filename}' and mimeType!='application/vnd.google-apps.folder'"

    daily_clients_files = service.files().list(
        q=query,
        spaces='drive',
        fields='files(id, name)'
    ).execute().get('files', [])
    
    if not daily_clients_files:
        logger.warning(f"Aucun fichier trouvé avec le nom {filename}")
        return None
    
    file_id = daily_clients_files[0]['id']
    logger.info(f"Fichier trouvé : {daily_clients_files[0]['name']} (ID : {file_id})")

    os.makedirs(f"{RAW_DATA_DIR}/clients/{date.year}/{date.month}", exist_ok=True)
    local_path = os.path.join(f"{RAW_DATA_DIR}/clients/{date.year}/{date.month}", f"{date.day}.csv")
    request = service.files().get_media(fileId=file_id)
    with open(local_path, 'wb') as fh:
        downloader = MediaIoBaseDownload(fh, request)
        done = False
        while not done:
            status, done = downloader.next_chunk()
            logger.info(f"Téléchargé {int(status.progress() * 100)}%")

    logger.info(f"Fichier téléchargé et enregistré dans : {local_path}")
    return local_path

def extract_products(date: datetime, service=connect_to_drive()):
    """
    Extrait le fichier produits depuis Google Drive pour une date donnée.
    """
    folder_id = "1oCx58vh2kKaMUeU3LnMvIj0jFCr0rQ2-"
    filename = f"products.csv"
    logger.info(f"Recherche du fichier : {filename} dans le dossier {folder_id}")

    products_files = service.files().list(
        q=f"'{folder_id}' in parents and name='{filename}' and mimeType!='application/vnd.google-apps.folder'",
        spaces='drive',
        fields='files(id, name)'
    ).execute().get('files', [])

    if not products_files:
        logger.warning(f"Aucun fichier trouvé avec le nom {filename} dans le dossier {folder_id}")
        return None

    file_id = products_files[0]['id']
    logger.info(f"Fichier trouvé : {products_files[0]['name']} (ID : {file_id})")

    os.makedirs(f"{RAW_DATA_DIR}/products/{date.year}/{date.month}", exist_ok=True)
    local_path = os.path.join(f"{RAW_DATA_DIR}/products/{date.year}/{date.month}", f"{date.day}.csv")

    request = service.files().get_media(fileId=file_id)
    fh = io.BytesIO()
    downloader = MediaIoBaseDownload(fh, request)
    done = False
    while not done:
        status, done = downloader.next_chunk()
        logger.info(f"Téléchargé {int(status.progress() * 100)}%")

    fh.seek(0)
    data = pd.read_csv(fh, sep=",")
    final_data = data[data.date == date.strftime("%Y-%m-%d")]
    logger.info(f"Aperçu des données produits pour {date.strftime('%Y-%m-%d')} : \n{final_data.head()}")
    if final_data.shape[0] > 0:
        final_data.to_csv(local_path, index=False)
        logger.info(f"Fichier téléchargé et enregistré dans : {local_path}")
        return local_path
    else:
        logger.warning(f"Aucune donnée correspondant à la date {date.strftime('%Y-%m-%d')}")
        return None

def extract_orders(date: datetime, db_path: str = "ecommerce_orders_may2024.db", table_name: str="ecommerce_orders"):
    """
    Extrait les commandes depuis la base SQLite pour une date donnée.
    """
    logger.info(f"Extraction des commandes pour {date.strftime('%Y-%m-%d')} depuis {db_path}")
    try:
        conn = sqlite3.connect(db_path)
        try:
            date_str = date.strftime("%Y-%m-%d")
            df = pd.read_sql_query(f'SELECT * FROM {table_name} WHERE order_date="{date_str}"', conn)
        finally:
            conn.close()
        
        if df.shape[0] > 0:
            os.makedirs(f"{RAW_DATA_DIR}/orders/{date.year}/{date.month}", exist_ok=True)
            local_path = os.path.join(f"{RAW_DATA_DIR}/orders/{date.year}/{date.month}", f"{date.day}.csv")
            df.to_csv(local_path, index=False)
            logger.info(f"Commandes extraites et enregistrées dans : {local_path}")
            return local_path
        else:
            logger.warning(f"Aucune donnée de commande trouvée pour {date_str}")
            return None
    except Exception as e:
        logger.error(f"Erreur lors de l'extraction des commandes : {e}")
        return None

def load_data(date: datetime):
    """
    Charge les données en utilisant les fonctions d'extraction.
    Args:
        date (datetime): Date pour laquelle extraire les données.
    Returns:
        tuple: DataFrames (clients_df, products_df, orders_df).
    """
    logger.info(f"Chargement des données pour {date.strftime('%Y-%m-%d')}")
    clients_path = extract_clients(date)
    clients_df = pd.read_csv(clients_path) if clients_path else pd.DataFrame()

    products_path = extract_products(date)
    products_df = pd.read_csv(products_path) if products_path else pd.DataFrame()

    orders_path = extract_orders(date)
    orders_df = pd.read_csv(orders_path) if orders_path else pd.DataFrame()

    return clients_df, products_df, orders_df

def clean_data(clients_df, products_df, orders_df):
    """
    Nettoie les DataFrames extraits.
    Returns:
        tuple: DataFrames nettoyés (clients_df, products_df, orders_df).
    """
    logger.info("Nettoyage des données...")
    if not clients_df.empty:
        clients_df = clients_df.dropna().drop_duplicates()
        clients_df['date'] = pd.to_datetime(clients_df['date'], errors='coerce')
        clients_df = clients_df[clients_df['date'].notna()]
        clients_df['customer_id'] = clients_df['customer_id'].astype('Int64')
        logger.info("Données clients nettoyées")

    if not products_df.empty:
        products_df = products_df.dropna().drop_duplicates()
        products_df['date'] = pd.to_datetime(products_df['date'], errors='coerce')
        products_df = products_df[products_df['date'].notna()]
        products_df['stock'] = pd.to_numeric(products_df['stock'], errors='coerce').fillna(0).astype(int)
        products_df = products_df[products_df['stock'] >= 0]
        logger.info("Données produits nettoyées")

    if not orders_df.empty:
        orders_df = orders_df.dropna().drop_duplicates()
        orders_df['order_date'] = pd.to_datetime(orders_df['order_date'], errors='coerce')
        orders_df = orders_df[orders_df['order_date'].notna()]
        if 'quantity' in orders_df.columns and 'unit_price' in orders_df.columns:
            orders_df['quantity'] = pd.to_numeric(orders_df['quantity'], errors='coerce').fillna(0).astype(int)
            orders_df['unit_price'] = pd.to_numeric(orders_df['unit_price'], errors='coerce').fillna(0)
        logger.info("Données commandes nettoyées")

    return clients_df, products_df, orders_df

def enrich_stock_variation(products_df):
    """
    Calcule la variation quotidienne du stock pour chaque produit.
    Returns: DataFrame avec la colonne 'stock_variation'.
    """
    if products_df.empty:
        logger.warning("DataFrame produits vide, aucune variation calculée")
        return products_df
    products_df = products_df.sort_values(['product_id', 'date'])
    products_df['stock_variation'] = products_df.groupby('product_id')['stock'].diff().fillna(0)
    logger.info("Variation quotidienne du stock calculée")
    return products_df

def enrich_stock_level(products_df):
    """
    Catégorise les stocks en faible (<50), moyen (50-100), élevé (>100).
    Returns: DataFrame avec la colonne 'stock_level'.
    """
    if products_df.empty:
        logger.warning("DataFrame produits vide, aucune catégorisation effectuée")
        return products_df
    products_df['stock_level'] = pd.cut(products_df['stock'],
                                        bins=[-float('inf'), 50, 100, float('inf')],
                                        labels=['Low', 'Medium', 'High'])
    logger.info("Niveaux de stock catégorisés")
    return products_df

def enrich_average_stock(products_df):
    """
    Calcule le stock moyen par produit.
    Returns: DataFrame avec la colonne 'avg_stock'.
    """
    if products_df.empty:
        logger.warning("DataFrame produits vide, aucun stock moyen calculé")
        return products_df
    avg_stock = products_df.groupby('product_name')['stock'].mean().reset_index()
    avg_stock.columns = ['product_name', 'avg_stock']
    products_df = products_df.merge(avg_stock, on='product_name', how='left')
    logger.info("Stock moyen par produit calculé")
    return products_df

def enrich_new_customers(clients_df):
    """
    Marque les clients comme nouveaux (tous nouveaux pour 2024-05-01).
    Returns: DataFrame avec la colonne 'is_new_customer'.
    """
    if clients_df.empty:
        logger.warning("DataFrame clients vide, aucun client marqué comme nouveau")
        return clients_df
    clients_df['is_new_customer'] = True
    logger.info("Clients marqués comme nouveaux")
    return clients_df

def enrich_cumulative_stock_variation(products_df):
    """
    Calcule la variation cumulée du stock par produit.
    Returns: DataFrame avec la colonne 'cumulative_stock_variation'.
    """
    if products_df.empty:
        logger.warning("DataFrame produits vide, aucune variation cumulée calculée")
        return products_df
    cum_variation = products_df.groupby('product_name')['stock_variation'].sum().reset_index()
    cum_variation.columns = ['product_name', 'cumulative_stock_variation']
    products_df = products_df.merge(cum_variation, on='product_name', how='left')
    logger.info("Variation cumulée du stock calculée")
    return products_df

def enrich_risk_products(products_df):
    """
    Identifie les produits avec un stock fréquemment faible (<50).
    Returns: DataFrame avec la colonne 'is_risk_product'.
    """
    if products_df.empty:
        logger.warning("DataFrame produits vide, aucun produit à risque identifié")
        return products_df
    low_stock_counts = products_df[products_df['stock_level'] == 'Low'].groupby('product_name').size()
    total_counts = products_df.groupby('product_name').size()
    risk_ratio = (low_stock_counts / total_counts).fillna(0)
    risk_products = risk_ratio[risk_ratio > 0.5].index
    products_df['is_risk_product'] = products_df['product_name'].isin(risk_products)
    logger.info("Produits à risque identifiés")
    return products_df

def enrich_revenue(orders_df):
    """
    Calcule le chiffre d'affaires total par commande (quantité * prix unitaire).
    Returns: DataFrame avec la colonne 'total_revenue'.
    """
    if orders_df.empty or 'quantity' not in orders_df.columns or 'unit_price' not in orders_df.columns:
        logger.warning("DataFrame commandes vide ou colonnes manquantes, aucun chiffre d'affaires calculé")
        return orders_df
    orders_df['total_revenue'] = orders_df['quantity'] * orders_df['unit_price']
    logger.info("Chiffre d'affaires calculé")
    return orders_df

def enrich_data(clients_df, products_df, orders_df):
    """
    Applique toutes les fonctions d'enrichissement.
    Returns: DataFrames enrichis (clients_df, products_df, orders_df).
    """
    logger.info("Application des enrichissements...")
    products_df = enrich_stock_variation(products_df)
    products_df = enrich_stock_level(products_df)
    products_df = enrich_average_stock(products_df)
    products_df = enrich_cumulative_stock_variation(products_df)
    products_df = enrich_risk_products(products_df)
    clients_df = enrich_new_customers(clients_df)
    orders_df = enrich_revenue(orders_df)
    logger.info("Enrichissements terminés")
    return clients_df, products_df, orders_df

def save_enriched_data(clients_df, products_df, orders_df, date):
    """
    Enregistre les DataFrames enrichis dans des fichiers CSV.
    """
    logger.info("Enregistrement des données enrichies...")
    os.makedirs(f"{RAW_DATA_DIR}/enriched/{date.year}/{date.month}", exist_ok=True)
    if not clients_df.empty:
        clients_path = os.path.join(f"{RAW_DATA_DIR}/enriched/{date.year}/{date.month}", f"enriched_clients_{date.strftime('%Y-%m-%d')}.csv")
        clients_df.to_csv(clients_path, index=False)
        logger.info(f"Clients enrichis enregistrés dans : {clients_path}")
    if not products_df.empty:
        products_path = os.path.join(f"{RAW_DATA_DIR}/enriched/{date.year}/{date.month}", f"enriched_products_{date.strftime('%Y-%m-%d')}.csv")
        products_df.to_csv(products_path, index=False)
        logger.info(f"Produits enrichis enregistrés dans : {products_path}")
    if not orders_df.empty:
        orders_path = os.path.join(f"{RAW_DATA_DIR}/enriched/{date.year}/{date.month}", f"enriched_orders_{date.strftime('%Y-%m-%d')}.csv")
        orders_df.to_csv(orders_path, index=False)
        logger.info(f"Commandes enrichies enregistrées dans : {orders_path}")

def main():
    try:
        date = datetime.strptime("2024-05-01", "%Y-%m-%d")
        logger.info(f"Début du traitement pour {date.strftime('%Y-%m-%d')}")
        
        clients_df, products_df, orders_df = load_data(date)
        clients_df, products_df, orders_df = clean_data(clients_df, products_df, orders_df)
        clients_df, products_df, orders_df = enrich_data(clients_df, products_df, orders_df)
        save_enriched_data(clients_df, products_df, orders_df, date)
        
        logger.info("\nAperçu des données clients enrichies :")
        print(clients_df.head())
        logger.info("\nAperçu des données produits enrichies :")
        print(products_df.head())
        logger.info("\nAperçu des données commandes enrichies :")
        print(orders_df.head() if not orders_df.empty else "Aucune donnée de commande disponible.")
        
        logger.info("\nRésumé des enrichissements :")
        if not clients_df.empty:
            logger.info(f"- Clients marqués comme nouveaux : {clients_df['is_new_customer'].sum()} clients")
        if not products_df.empty:
            logger.info(f"- Variations de stock significatives (somme absolue > 100) :")
            print(products_df.groupby('product_name')['cumulative_stock_variation'].first()[lambda x: x.abs() > 100])
            logger.info(f"- Produits à risque (stock faible fréquent) :")
            print(products_df[products_df['is_risk_product']]['product_name'].unique())
        if not orders_df.empty and 'total_revenue' in orders_df.columns:
            logger.info(f"- Chiffre d'affaires total pour {date.strftime('%Y-%m-%d')} : {orders_df['total_revenue'].sum()}")

    except FileNotFoundError as e:
        logger.error(f"Erreur : {e}")
        logger.error("Vérifiez que le fichier de credentials Google Drive existe et que les dossiers/fichiers sont accessibles.")
    except Exception as e:
        logger.error(f"Une erreur inattendue s'est produite : {e}")

if __name__ == "__main__":
    main()
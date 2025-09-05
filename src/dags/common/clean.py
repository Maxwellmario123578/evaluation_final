import pandas as pd
import os
from datetime import datetime
import logging

# Configuration du logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Configuration des répertoires
DATA_DIR = "data"
RAW_DATA_DIR = os.path.join(DATA_DIR, "raw_data")
CLEANED_DATA_DIR = os.path.join(DATA_DIR, "cleaned_data")

def clean_clients(date: datetime):
    """
    Nettoie les données des clients pour une date donnée.
    """
    logger.info(f"Nettoyage des données clients pour {date.strftime('%Y-%m-%d')}")
    input_path = os.path.join(f"{RAW_DATA_DIR}/clients/{date.year}/{date.month}", f"{date.day}.csv")
    
    if not os.path.exists(input_path):
        logger.error(f"Le fichier {input_path} n'existe pas")
        return None
    
    try:
        # Charger les données
        clients_df = pd.read_csv(input_path)
        logger.info(f"Données clients chargées : {clients_df.shape[0]} lignes")
        
        # Mettre les colonnes en minuscules
        clients_df.columns = clients_df.columns.str.lower()
        
        # Supprimer les clients avec customer_id vide
        clients_df = clients_df[clients_df['customer_id'].notna()]
        logger.info(f"Après suppression des customer_id vides : {clients_df.shape[0]} lignes")
        
        # Gérer les valeurs manquantes dans customerid
        clients_df['customerid'] = clients_df['customer_id'].fillna('other')
        
        # Convertir customer_id en entier (sauf pour 'other')
        clients_df['customer_id'] = clients_df['customer_id'].apply(lambda x: int(x) if isinstance(x, (int, float)) and pd.notna(x) else x)
        
        # Convertir la colonne date en datetime
        clients_df['date'] = pd.to_datetime(clients_df['date'], errors='coerce')
        clients_df = clients_df[clients_df['date'].notna()]
        logger.info(f"Après conversion de date : {clients_df.shape[0]} lignes")
        
        # Supprimer les doublons
        clients_df = clients_df.drop_duplicates()
        logger.info(f"Après suppression des doublons : {clients_df.shape[0]} lignes")
        
        # Afficher le header
        logger.info("\nAperçu du header des données clients nettoyées :")
        print(clients_df.head())
        
        # Enregistrer les données nettoyées
        os.makedirs(f"{CLEANED_DATA_DIR}/clients/{date.year}/{date.month}", exist_ok=True)
        output_path = os.path.join(f"{CLEANED_DATA_DIR}/clients/{date.year}/{date.month}", f"{date.day}.csv")
        clients_df.to_csv(output_path, index=False)
        logger.info(f"Données clients nettoyées enregistrées dans : {output_path}")
        
        return output_path
    
    except Exception as e:
        logger.error(f"Erreur lors du nettoyage des données clients : {e}")
        return None

def clean_products(date: datetime):
    """
    Nettoie les données des produits pour une date donnée.
    """
    logger.info(f"Nettoyage des données produits pour {date.strftime('%Y-%m-%d')}")
    input_path = os.path.join(f"{RAW_DATA_DIR}/products/{date.year}/{date.month}", f"{date.day}.csv")
    
    if not os.path.exists(input_path):
        logger.error(f"Le fichier {input_path} n'existe pas")
        return None
    
    try:
        # Charger les données
        products_df = pd.read_csv(input_path)
        logger.info(f"Données produits chargées : {products_df.shape[0]} lignes")
        
        # Mettre les colonnes en minuscules
        products_df.columns = products_df.columns.str.lower()
        
        # Supprimer les quantités négatives
        products_df = products_df[products_df['stock'] >= 0]
        logger.info(f"Après suppression des quantités négatives : {products_df.shape[0]} lignes")
        
        # Convertir la colonne date en datetime
        products_df['date'] = pd.to_datetime(products_df['date'], errors='coerce')
        products_df = products_df[products_df['date'].notna()]
        logger.info(f"Après conversion de date : {products_df.shape[0]} lignes")
        
        # Supprimer les doublons
        products_df = products_df.drop_duplicates()
        logger.info(f"Après suppression des doublons : {products_df.shape[0]} lignes")
        
        # Afficher le header
        logger.info("\nAperçu du header des données produits nettoyées :")
        print(products_df.head())
        
        # Enregistrer les données nettoyées
        os.makedirs(f"{CLEANED_DATA_DIR}/products/{date.year}/{date.month}", exist_ok=True)
        output_path = os.path.join(f"{CLEANED_DATA_DIR}/products/{date.year}/{date.month}", f"{date.day}.csv")
        products_df.to_csv(output_path, index=False)
        logger.info(f"Données produits nettoyées enregistrées dans : {output_path}")
        
        return output_path
    
    except Exception as e:
        logger.error(f"Erreur lors du nettoyage des données produits : {e}")
        return None

def clean_orders(date: datetime, db_path: str = "ecommerce_orders_may2024.db", table_name: str = "ecommerce_orders"):
    """
    Nettoie les données des commandes pour une date donnée.
    """
    logger.info(f"Nettoyage des données commandes pour {date.strftime('%Y-%m-%d')}")
    input_path = os.path.join(f"{RAW_DATA_DIR}/orders/{date.year}/{date.month}", f"{date.day}.csv")
    
    if not os.path.exists(input_path):
        logger.error(f"Le fichier {input_path} n'existe pas")
        return None
    
    try:
        # Charger les données
        orders_df = pd.read_csv(input_path)
        logger.info(f"Données commandes chargées : {orders_df.shape[0]} lignes")
        
        # Mettre les colonnes en minuscules
        orders_df.columns = orders_df.columns.str.lower()
        
        # Supprimer les quantités négatives
        orders_df = orders_df[orders_df['quantity'] >= 0]
        logger.info(f"Après suppression des quantités négatives : {orders_df.shape[0]} lignes")
        
        # Convertir la colonne date en datetime
        orders_df['order_date'] = pd.to_datetime(orders_df['order_date'], errors='coerce')
        orders_df = orders_df[orders_df['order_date'].notna()]
        logger.info(f"Après conversion de date : {orders_df.shape[0]} lignes")
        
        # Supprimer les doublons
        orders_df = orders_df.drop_duplicates()
        logger.info(f"Après suppression des doublons : {orders_df.shape[0]} lignes")
        
        # Afficher le header
        logger.info("\nAperçu du header des données commandes nettoyées :")
        print(orders_df.head())
        
        # Enregistrer les données nettoyées
        os.makedirs(f"{CLEANED_DATA_DIR}/orders/{date.year}/{date.month}", exist_ok=True)
        output_path = os.path.join(f"{CLEANED_DATA_DIR}/orders/{date.year}/{date.month}", f"{date.day}.csv")
        orders_df.to_csv(output_path, index=False)
        logger.info(f"Données commandes nettoyées enregistrées dans : {output_path}")
        
        return output_path
    
    except Exception as e:
        logger.error(f"Erreur lors du nettoyage des données commandes : {e}")
        return None

def main():
    """
    Exécute le nettoyage des données pour une date donnée.
    """
    try:
        date = datetime.strptime("2024-05-01", "%Y-%m-%d")
        logger.info(f"Début du nettoyage pour {date.strftime('%Y-%m-%d')}")
        
        # Nettoyer les données
        clients_path = clean_clients(date)
        products_path = clean_products(date)
        orders_path = clean_orders(date)
        
        logger.info("Résumé du nettoyage :")
        if clients_path:
            logger.info(f"- Données clients nettoyées enregistrées dans : {clients_path}")
        else:
            logger.warning("- Aucun fichier client nettoyé")
        if products_path:
            logger.info(f"- Données produits nettoyées enregistrées dans : {products_path}")
        else:
            logger.warning("- Aucun fichier produit nettoyé")
        if orders_path:
            logger.info(f"- Données commandes nettoyées enregistrées dans : {orders_path}")
        else:
            logger.warning("- Aucun fichier commande nettoyé")
        
    except Exception as e:
        logger.error(f"Une erreur inattendue s'est produite : {e}")

if __name__ == "__main__":
    main()
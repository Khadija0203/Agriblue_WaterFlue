# Modèle ML Ensemble pour prédiction irrigation
# Adapté du code Google Colab AgriBlue WaterFlue

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import joblib
import logging
from typing import Dict, Any, Tuple, Optional
import os
from datetime import datetime

from data.weather_generator import WeatherDataGenerator
from data.irrigation_calculator import add_labels_to_dataset

logger = logging.getLogger(__name__)


class IrrigationModel:
    """Modèle de prédiction du besoin en irrigation (ENSEMBLE)"""

    def __init__(self):
        """Initialisation du modèle ensemble"""
        
        # Modèles de l'ensemble
        self.rf_model = RandomForestRegressor(
            n_estimators=100,
            max_depth=15,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1
        )
        
        self.gb_model = GradientBoostingRegressor(
            n_estimators=100,
            max_depth=8,
            learning_rate=0.1,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42
        )
        
        # Preprocessing
        self.scaler = StandardScaler()
        self.label_encoders = {}
        
        # Colonnes features
        self.numerical_features = [
            'day_of_year', 'days_since_planting', 'temperature_avg',
            'temperature_min', 'temperature_max', 'humidity_avg',
            'rainfall_7d', 'rainfall_daily', 'wind_speed', 'pressure',
            'cloudiness', 'et0_daily', 'soil_moisture'
        ]
        
        self.categorical_features = ['crop_type', 'phenology_stage', 'soil_type']
        
        # Métadonnées modèle
        self.is_trained = False
        self.training_date = None
        self.model_version = "1.0"

    def prepare_features(self, df: pd.DataFrame, fit_encoders: bool = False) -> np.ndarray:
        """
        Préparation des features pour le modèle
        
        Args:
            df: DataFrame avec données brutes
            fit_encoders: Si True, entraîne les encoders (mode train)
            
        Returns:
            Array numpy avec features preprocessées
        """
        
        df_processed = df.copy()
        
        # 1. Features temporelles additionnelles
        df_processed['month'] = (df_processed['day_of_year'] / 30.44).astype(int) + 1
        df_processed['season'] = pd.cut(
            df_processed['day_of_year'], 
            bins=[0, 79, 171, 265, 366], 
            labels=[1, 2, 3, 4]  # hiver, printemps, été, automne
        ).astype(int)
        
        # 2. Features météo dérivées
        df_processed['temp_range'] = df_processed['temperature_max'] - df_processed['temperature_min']
        df_processed['vapor_pressure_deficit'] = (
            (100 - df_processed['humidity_avg']) / 100 * 
            6.108 * np.exp(17.27 * df_processed['temperature_avg'] / (df_processed['temperature_avg'] + 237.3))
        )
        
        # 3. Features sol dérivées
        df_processed['soil_stress'] = np.where(df_processed['soil_moisture'] < 30, 1, 0)
        
        # 4. Encodage variables catégorielles
        for col in self.categorical_features:
            if col in df_processed.columns:
                if fit_encoders:
                    le = LabelEncoder()
                    df_processed[f'{col}_encoded'] = le.fit_transform(df_processed[col].astype(str))
                    self.label_encoders[col] = le
                else:
                    if col in self.label_encoders:
                        # Gérer les nouvelles valeurs non vues à l'entraînement
                        le = self.label_encoders[col]
                        def safe_transform(value):
                            try:
                                return le.transform([str(value)])[0]
                            except ValueError:
                                return 0  # Valeur par défaut
                        
                        df_processed[f'{col}_encoded'] = df_processed[col].astype(str).apply(safe_transform)
                    else:
                        df_processed[f'{col}_encoded'] = 0
        
        # 5. Sélection features finales
        feature_columns = (
            self.numerical_features + 
            [f'{col}_encoded' for col in self.categorical_features] +
            ['month', 'season', 'temp_range', 'vapor_pressure_deficit', 'soil_stress']
        )
        
        # Vérifier colonnes disponibles
        available_columns = [col for col in feature_columns if col in df_processed.columns]
        if len(available_columns) != len(feature_columns):
            missing = set(feature_columns) - set(available_columns)
            logger.warning(f"Colonnes manquantes : {missing}")
        
        X = df_processed[available_columns].fillna(0).values
        
        # 6. Normalisation
        if fit_encoders:
            X = self.scaler.fit_transform(X)
        else:
            X = self.scaler.transform(X)
        
        return X

    def train(self, X_train: np.ndarray, y_train: np.ndarray) -> Dict[str, Any]:
        """
        Entraînement du modèle ensemble
        
        Args:
            X_train: Features d'entraînement
            y_train: Labels d'entraînement
            
        Returns:
            Métriques d'entraînement
        """
        
        logger.info("🤖 Début entraînement modèle ensemble...")
        
        # Entraînement RandomForest
        logger.info("   Entraînement RandomForest...")
        self.rf_model.fit(X_train, y_train)
        
        # Entraînement GradientBoosting
        logger.info("   Entraînement GradientBoosting...")
        self.gb_model.fit(X_train, y_train)
        
        # Prédictions train pour métrics
        rf_pred = self.rf_model.predict(X_train)
        gb_pred = self.gb_model.predict(X_train)
        ensemble_pred = (rf_pred + gb_pred) / 2
        
        # Métriques
        metrics = {
            'train_mae': mean_absolute_error(y_train, ensemble_pred),
            'train_rmse': np.sqrt(mean_squared_error(y_train, ensemble_pred)),
            'train_r2': r2_score(y_train, ensemble_pred),
            'samples_count': len(y_train)
        }
        
        self.is_trained = True
        self.training_date = datetime.now()
        
        logger.info(f"✅ Entraînement terminé - MAE: {metrics['train_mae']:.3f}, R²: {metrics['train_r2']:.3f}")
        
        return metrics

    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        Prédiction avec modèle ensemble
        
        Args:
            X: Features à prédire
            
        Returns:
            Prédictions (mm/jour)
        """
        
        if not self.is_trained:
            raise ValueError("Modèle non entraîné. Utiliser train() d'abord.")
        
        # Prédictions des deux modèles
        rf_pred = self.rf_model.predict(X)
        gb_pred = self.gb_model.predict(X)
        
        # Moyenne pondérée (ensemble)
        ensemble_pred = 0.6 * rf_pred + 0.4 * gb_pred  # RF légèrement favorisé
        
        # Post-processing
        ensemble_pred = np.maximum(0, ensemble_pred)  # Pas de valeurs négatives
        ensemble_pred = np.round(ensemble_pred, 1)     # Arrondir à 0.1mm
        
        return ensemble_pred

    def evaluate(self, X_test: np.ndarray, y_test: np.ndarray) -> Dict[str, Any]:
        """
        Évaluation complète du modèle
        
        Args:
            X_test: Features de test
            y_test: Labels de test
            
        Returns:
            Métriques d'évaluation détaillées
        """
        
        # Prédictions individuelles
        rf_pred = self.rf_model.predict(X_test)
        gb_pred = self.gb_model.predict(X_test)
        ensemble_pred = self.predict(X_test)
        
        # Métriques par modèle
        results = {
            'ensemble': {
                'mae': mean_absolute_error(y_test, ensemble_pred),
                'rmse': np.sqrt(mean_squared_error(y_test, ensemble_pred)),
                'r2': r2_score(y_test, ensemble_pred),
                'predictions': ensemble_pred
            },
            'random_forest': {
                'mae': mean_absolute_error(y_test, rf_pred),
                'rmse': np.sqrt(mean_squared_error(y_test, rf_pred)),
                'r2': r2_score(y_test, rf_pred)
            },
            'gradient_boosting': {
                'mae': mean_absolute_error(y_test, gb_pred),
                'rmse': np.sqrt(mean_squared_error(y_test, gb_pred)),
                'r2': r2_score(y_test, gb_pred)
            }
        }
        
        # Métriques par classe (irrigation=0 vs >0)
        zero_mask = y_test == 0
        nonzero_mask = y_test > 0
        
        if nonzero_mask.sum() > 0:
            results['irrigation_needed'] = {
                'mae': mean_absolute_error(y_test[nonzero_mask], ensemble_pred[nonzero_mask]),
                'rmse': np.sqrt(mean_squared_error(y_test[nonzero_mask], ensemble_pred[nonzero_mask])),
                'r2': r2_score(y_test[nonzero_mask], ensemble_pred[nonzero_mask]),
                'count': nonzero_mask.sum()
            }
        
        if zero_mask.sum() > 0:
            results['no_irrigation'] = {
                'accuracy': np.mean((ensemble_pred[zero_mask] < 1.0)),  # Précision classe 0
                'false_positive_rate': np.mean(ensemble_pred[zero_mask] >= 1.0),
                'count': zero_mask.sum()
            }
        
        # Meilleur modèle
        best_model = min(results.keys(), key=lambda k: results[k].get('mae', float('inf')))
        results['best_model'] = best_model
        
        logger.info(f"📊 Évaluation - Ensemble MAE: {results['ensemble']['mae']:.3f}, R²: {results['ensemble']['r2']:.3f}")
        
        return results

    def save_model(self, filepath: str = 'models/saved/irrigation_model_ensemble.joblib') -> bool:
        """
        Sauvegarde du modèle complet
        
        Args:
            filepath: Chemin de sauvegarde
            
        Returns:
            True si succès
        """
        
        try:
            # Créer dossier si nécessaire
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            
            # Données à sauvegarder
            model_data = {
                'rf_model': self.rf_model,
                'gb_model': self.gb_model,
                'scaler': self.scaler,
                'label_encoders': self.label_encoders,
                'numerical_features': self.numerical_features,
                'categorical_features': self.categorical_features,
                'is_trained': self.is_trained,
                'training_date': self.training_date,
                'model_version': self.model_version
            }
            
            joblib.dump(model_data, filepath)
            logger.info(f"💾 Modèle sauvegardé : {filepath}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erreur sauvegarde : {e}")
            return False

    @classmethod
    def load_model(cls, filepath: str = 'models/saved/irrigation_model_ensemble.joblib') -> 'IrrigationModel':
        """
        Chargement du modèle sauvegardé
        
        Args:
            filepath: Chemin du modèle
            
        Returns:
            Instance IrrigationModel chargée
        """
        
        try:
            model_data = joblib.load(filepath)
            
            # Créer nouvelle instance
            model = cls()
            
            # Charger tous les composants
            model.rf_model = model_data['rf_model']
            model.gb_model = model_data['gb_model']
            model.scaler = model_data['scaler']
            model.label_encoders = model_data['label_encoders']
            model.numerical_features = model_data['numerical_features']
            model.categorical_features = model_data['categorical_features']
            model.is_trained = model_data['is_trained']
            model.training_date = model_data.get('training_date')
            model.model_version = model_data.get('model_version', '1.0')
            
            logger.info(f"📥 Modèle chargé : {filepath}")
            logger.info(f"   Entraîné le : {model.training_date}")
            
            return model
            
        except Exception as e:
            logger.error(f"❌ Erreur chargement : {e}")
            raise


def train_and_evaluate_model(n_samples: int = 7000) -> IrrigationModel:
    """
    Pipeline complet d'entraînement et évaluation
    
    Args:
        n_samples: Nombre d'échantillons à générer
        
    Returns:
        Modèle entraîné
    """
    
    logger.info("="*80)
    logger.info(f"🚀 PIPELINE ENTRAÎNEMENT MODÈLE D'IRRIGATION")
    logger.info("="*80)
    
    # 1. Génération dataset
    logger.info("1️⃣ Génération dataset...")
    generator = WeatherDataGenerator(seed=42)
    df = generator.generate_dataset(n_samples=n_samples)
    
    # Sauvegarde temporaire
    temp_file = 'data/generated/temp_dataset.csv'
    os.makedirs('data/generated', exist_ok=True)
    df.to_csv(temp_file, index=False)
    
    # 2. Ajout labels irrigation
    logger.info("2️⃣ Calcul labels irrigation...")
    labeled_file = 'data/generated/dataset_labeled.csv'
    df_labeled = add_labels_to_dataset(temp_file, labeled_file)
    
    # 3. Split train/test
    logger.info("3️⃣ Split train/test...")
    train_df, test_df = train_test_split(
        df_labeled, 
        test_size=0.2, 
        random_state=42, 
        stratify=df_labeled['crop_type']
    )
    
    # 4. Préparation features
    logger.info("4️⃣ Préparation features...")
    model = IrrigationModel()
    
    X_train = model.prepare_features(train_df, fit_encoders=True)
    y_train = train_df['irrigation_mm'].values
    
    X_test = model.prepare_features(test_df, fit_encoders=False)
    y_test = test_df['irrigation_mm'].values
    
    # 5. Entraînement
    logger.info("5️⃣ Entraînement...")
    train_metrics = model.train(X_train, y_train)
    
    # 6. Évaluation
    logger.info("6️⃣ Évaluation...")
    eval_metrics = model.evaluate(X_test, y_test)
    
    # 7. Sauvegarde
    logger.info("7️⃣ Sauvegarde...")
    model.save_model()
    
    # 8. Résumé
    logger.info("="*80)
    logger.info("✅ ENTRAÎNEMENT TERMINÉ")
    logger.info("="*80)
    logger.info(f"📊 Ensemble - MAE: {eval_metrics['ensemble']['mae']:.3f}mm, R²: {eval_metrics['ensemble']['r2']:.3f}")
    logger.info(f"🎯 Échantillons: {len(train_df)} train, {len(test_df)} test")
    logger.info(f"💾 Modèle sauvegardé dans models/saved/")
    
    return model


if __name__ == "__main__":
    # Configuration logging
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    
    # Entraînement avec dataset réduit pour test
    model = train_and_evaluate_model(n_samples=1000)
    
    # Test prédiction simple
    test_data = pd.DataFrame([{
        'day_of_year': 180,
        'crop_type': 'maïs',
        'days_since_planting': 75,
        'phenology_stage': 'floraison',
        'temperature_avg': 28.0,
        'temperature_min': 20.0,
        'temperature_max': 35.0,
        'humidity_avg': 55.0,
        'rainfall_7d': 5.0,
        'rainfall_daily': 0.0,
        'wind_speed': 3.0,
        'pressure': 1015.0,
        'cloudiness': 30.0,
        'et0_daily': 6.5,
        'soil_moisture': 35.0,
        'soil_type': 'limoneux'
    }])
    
    X_test = model.prepare_features(test_data)
    prediction = model.predict(X_test)
    
    print(f"\n🌾 Test prédiction : {prediction[0]} mm/jour")
    print(f"   Conditions : Maïs floraison, sol limoneux 35%, temp 28°C")
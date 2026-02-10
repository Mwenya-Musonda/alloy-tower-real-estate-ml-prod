"""
Model loading and prediction utilities.
"""
import joblib
import streamlit as st
from typing import Tuple, Any, List

# Import sklearn to ensure it's available when unpickling models
try:
    import sklearn
    import sklearn.ensemble
    import sklearn.pipeline
    import sklearn.compose
    import sklearn.preprocessing
except ImportError as e:
    st.error(f"scikit-learn not found: {e}")
    st.info("Please install scikit-learn: pip install scikit-learn")
    raise

from app.constants import (
    DOM_MODEL_PATH, PRICE_MODEL_PATH, FEATURE_COLUMNS_PATH,
    RISK_LOW_THRESHOLD, RISK_MEDIUM_THRESHOLD
)


@st.cache_resource
def load_models() -> Tuple[Any, Any, List[str]]:
    """
    Load trained models and feature columns.
    
    Returns:
        Tuple of (dom_model, price_model, feature_columns)
        
    Raises:
        FileNotFoundError: If model files don't exist
    """
    import os
    
    # Check if model files exist
    if not os.path.exists(DOM_MODEL_PATH):
        raise FileNotFoundError(f"DOM model not found at: {DOM_MODEL_PATH}")
    if not os.path.exists(PRICE_MODEL_PATH):
        raise FileNotFoundError(f"Price model not found at: {PRICE_MODEL_PATH}")
    if not os.path.exists(FEATURE_COLUMNS_PATH):
        raise FileNotFoundError(f"Feature columns not found at: {FEATURE_COLUMNS_PATH}")
    
    try:
        dom_model = joblib.load(DOM_MODEL_PATH)
        price_model = joblib.load(PRICE_MODEL_PATH)
        feature_cols = joblib.load(FEATURE_COLUMNS_PATH)
        return dom_model, price_model, feature_cols
    except Exception as e:
        st.error(f"Error loading models: {str(e)}")
        st.info("Please ensure scikit-learn is installed: pip install scikit-learn")
        raise


def predict_dom(model: Any, X) -> float:
    """
    Predict days on market.
    
    Args:
        model: Trained DOM model
        X: Input features DataFrame
        
    Returns:
        Predicted DOM value
    """
    return float(model.predict(X)[0])


def predict_price(model: Any, X) -> float:
    """
    Predict property price.
    
    Args:
        model: Trained price model
        X: Input features DataFrame
        
    Returns:
        Predicted price value
    """
    return float(model.predict(X)[0])


def get_risk_level(predicted_dom: float) -> str:
    """
    Determine risk level based on predicted DOM.
    
    Args:
        predicted_dom: Predicted days on market
        
    Returns:
        Risk level string: "Low", "Medium", or "High"
    """
    if predicted_dom <= RISK_LOW_THRESHOLD:
        return "Low"
    elif predicted_dom <= RISK_MEDIUM_THRESHOLD:
        return "Medium"
    else:
        return "High"

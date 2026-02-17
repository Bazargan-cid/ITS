import pickle
import json
import pandas as pd

def model_fn(model_dir):
    """Load model from the model directory"""
    with open(f'{model_dir}/model.pkl', 'rb') as f:
        model = pickle.load(f)
    return model

def input_fn(request_body, content_type='application/json'):
    """Parse input data"""
    if content_type == 'application/json':
        data = json.loads(request_body)
        return pd.DataFrame([data])
    else:
        raise ValueError(f"Unsupported content type: {content_type}")

def predict_fn(input_data, model):
    """Make prediction"""
    prediction = model.predict(input_data)[0]
    probability = model.predict_proba(input_data)[0][1]
    
    return {
        'prediction': int(prediction),
        'probability': float(probability)
    }

def output_fn(prediction, accept='application/json'):
    """Format output"""
    if accept == 'application/json':
        return json.dumps(prediction), accept
    raise ValueError(f"Unsupported accept type: {accept}")

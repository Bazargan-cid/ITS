import boto3
import json
import pandas as pd
from fastapi import FastAPI, HTTPException, File, UploadFile, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn
import io
from datetime import datetime
from decimal import Decimal
import uuid

app = FastAPI(title="Customer Churn Prediction API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# AWS Clients
SAGEMAKER_ENDPOINT = "churn-prediction-endpoint"
BUCKET_NAME = "powerbank9"
sagemaker_runtime = boto3.client('sagemaker-runtime')
bedrock_runtime = boto3.client('bedrock-runtime', region_name='us-east-1')
dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
s3_client = boto3.client('s3')

# DynamoDB Tables (will be created if not exist)
try:
    predictions_table = dynamodb.Table('churn-predictions')
    transactions_table = dynamodb.Table('customer-transactions')
except:
    predictions_table = None
    transactions_table = None

class CustomerFeatures(BaseModel):
    customer_id: str = Field(default="GUEST")
    CreditScore: float
    Age: float
    Tenure: float
    Balance: float
    NumOfProducts: float = Field(default=1)
    HasCrCard: float = Field(default=0)
    IsActiveMember: float = Field(default=1)
    EstimatedSalary: float = Field(default=50000)

class Transaction(BaseModel):
    customer_id: str
    amount: float
    transaction_type: str
    description: str = ""



def predict_sagemaker(features: dict) -> tuple:
    """Call SageMaker endpoint for prediction"""
    payload = json.dumps(features)
    
    response = sagemaker_runtime.invoke_endpoint(
        EndpointName=SAGEMAKER_ENDPOINT,
        ContentType='application/json',
        Body=payload
    )
    
    result = json.loads(response['Body'].read().decode())
    return result['prediction'], result['probability']

def generate_insights(customer: dict, prediction: int, probability: float) -> str:
    """Generate AI insights using Bedrock"""
    try:
        prompt = f"""Customer churn analysis:

Profile: Credit {customer['CreditScore']}, Age {customer['Age']}, Tenure {customer['Tenure']}y, Balance ${customer['Balance']:,.0f}
Prediction: {'CHURN' if prediction == 1 else 'STAY'} ({probability:.0%})

Provide brief insights and retention tips (max 100 words)."""

        body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 200,
            "messages": [{"role": "user", "content": prompt}]
        })
        
        response = bedrock_runtime.invoke_model(
            modelId="arn:aws:bedrock:us-east-1:991727098664:inference-profile/global.anthropic.claude-haiku-4-5-20251001-v1:0",
            body=body
        )
        
        result = json.loads(response['body'].read())
        return result['content'][0]['text']
    except:
        return "AI insights unavailable"

def save_prediction(customer_id: str, customer_data: dict, prediction: int, probability: float, insights: str):
    """Save prediction to DynamoDB"""
    if predictions_table:
        try:
            predictions_table.put_item(
                Item={
                    'prediction_id': str(uuid.uuid4()),
                    'customer_id': customer_id,
                    'timestamp': datetime.now().isoformat(),
                    'customer_data': json.dumps(customer_data),
                    'churn_prediction': int(prediction),
                    'probability': Decimal(str(probability)),
                    'ai_insights': insights,
                    'ttl': int(datetime.now().timestamp()) + 31536000
                }
            )
        except Exception as e:
            print(f"Error saving prediction: {e}")

def save_transaction(customer_id: str, amount: float, transaction_type: str, description: str, balance_after: float):
    """Save transaction to DynamoDB"""
    if transactions_table:
        try:
            transactions_table.put_item(
                Item={
                    'transaction_id': str(uuid.uuid4()),
                    'customer_id': customer_id,
                    'timestamp': datetime.now().isoformat(),
                    'amount': Decimal(str(amount)),
                    'type': transaction_type,
                    'description': description,
                    'balance_after': Decimal(str(balance_after)),
                    'ttl': int(datetime.now().timestamp()) + 31536000
                }
            )
        except Exception as e:
            print(f"Error saving transaction: {e}")

async def export_training_data():
    """Export predictions to S3 for model retraining"""
    if predictions_table:
        try:
            response = predictions_table.scan()
            items = response.get('Items', [])
            
            data = []
            for item in items:
                customer_data = json.loads(item['customer_data'])
                customer_data['Exited'] = item['churn_prediction']
                data.append(customer_data)
            
            if data:
                df = pd.DataFrame(data)
                csv_buffer = io.StringIO()
                df.to_csv(csv_buffer, index=False)
                
                s3_client.put_object(
                    Bucket=BUCKET_NAME,
                    Key=f'training-data/churn_data_{datetime.now().strftime("%Y%m%d")}.csv',
                    Body=csv_buffer.getvalue()
                )
                print("Training data exported to S3")
        except Exception as e:
            print(f"Error exporting: {e}")

@app.post("/predict")
async def predict(customer: CustomerFeatures, background_tasks: BackgroundTasks):
    """Single customer prediction with history tracking"""
    customer_dict = customer.dict()
    customer_id = customer_dict.pop('customer_id')
    
    try:
        prediction, probability = predict_sagemaker(customer_dict)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"SageMaker error: {str(e)}")
    
    insights = generate_insights(customer_dict, prediction, probability)
    
    # Save to DynamoDB in background
    background_tasks.add_task(save_prediction, customer_id, customer_dict, prediction, probability, insights)
    
    return {
        "customer_id": customer_id,
        "churn_prediction": int(prediction),
        "probability": float(probability),
        "ai_insights": insights
    }

@app.post("/transaction")
async def record_transaction(transaction: Transaction, background_tasks: BackgroundTasks):
    """Record customer transaction"""
    background_tasks.add_task(
        save_transaction,
        transaction.customer_id,
        transaction.amount,
        transaction.transaction_type,
        transaction.description,
        transaction.amount
    )
    
    return {
        "transaction_id": str(uuid.uuid4()),
        "customer_id": transaction.customer_id,
        "status": "recorded"
    }

@app.get("/customer/{customer_id}/history")
async def get_customer_history(customer_id: str):
    """Get customer prediction and transaction history"""
    if not predictions_table or not transactions_table:
        raise HTTPException(status_code=503, detail="Database not configured")
    
    try:
        pred_response = predictions_table.query(
            IndexName='customer_id-index',
            KeyConditionExpression='customer_id = :cid',
            ExpressionAttributeValues={':cid': customer_id},
            ScanIndexForward=False,
            Limit=10
        )
        
        trans_response = transactions_table.query(
            KeyConditionExpression='customer_id = :cid',
            ExpressionAttributeValues={':cid': customer_id},
            ScanIndexForward=False,
            Limit=50
        )
        
        return {
            "customer_id": customer_id,
            "predictions": pred_response.get('Items', []),
            "transactions": trans_response.get('Items', [])
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/predict-batch")
async def predict_batch(file: UploadFile = File(...), background_tasks: BackgroundTasks = None):
    """Batch prediction from CSV/Excel file"""
    contents = await file.read()
    
    try:
        if file.filename.endswith('.csv'):
            df = pd.read_csv(io.BytesIO(contents))
        elif file.filename.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(io.BytesIO(contents))
        else:
            raise HTTPException(status_code=400, detail="File must be CSV or Excel")
        
        required_cols = ['CreditScore', 'Age', 'Tenure', 'Balance']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            raise HTTPException(status_code=400, detail=f"Missing columns: {missing_cols}")
        
        if 'customer_id' not in df.columns:
            df['customer_id'] = [f"CUST{i:04d}" for i in range(len(df))]
        if 'NumOfProducts' not in df.columns:
            df['NumOfProducts'] = 1
        if 'HasCrCard' not in df.columns:
            df['HasCrCard'] = 0
        if 'IsActiveMember' not in df.columns:
            df['IsActiveMember'] = 1
        if 'EstimatedSalary' not in df.columns:
            df['EstimatedSalary'] = 50000
        
        results = []
        for idx, row in df.iterrows():
            customer_id = str(row['customer_id'])
            customer_dict = {
                'CreditScore': float(row['CreditScore']),
                'Age': float(row['Age']),
                'Tenure': float(row['Tenure']),
                'Balance': float(row['Balance']),
                'NumOfProducts': float(row['NumOfProducts']),
                'HasCrCard': float(row['HasCrCard']),
                'IsActiveMember': float(row['IsActiveMember']),
                'EstimatedSalary': float(row['EstimatedSalary'])
            }
            
            try:
                prediction, probability = predict_sagemaker(customer_dict)
                insights = generate_insights(customer_dict, prediction, probability)
                
                if background_tasks:
                    background_tasks.add_task(save_prediction, customer_id, customer_dict, prediction, probability, insights)
                
                results.append({
                    "customer_id": customer_id,
                    "churn_prediction": int(prediction),
                    "probability": float(probability),
                    "status": "CHURN" if prediction == 1 else "STAY"
                })
            except Exception as e:
                results.append({"customer_id": customer_id, "error": str(e)})
        
        total = len(results)
        churn_count = sum(1 for r in results if r.get('churn_prediction') == 1)
        
        return {
            "total_customers": total,
            "churn_count": churn_count,
            "stay_count": total - churn_count,
            "churn_rate": f"{(churn_count/total*100):.1f}%",
            "predictions": results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/export-training-data")
async def trigger_export(background_tasks: BackgroundTasks):
    """Export all predictions to S3 for model retraining"""
    background_tasks.add_task(export_training_data)
    return {"status": "Export started", "message": "Training data will be exported to S3"}

@app.get("/")
async def root():
    return {
        "message": "Customer Churn Prediction API - Complete System",
        "status": "running",
        "endpoint": SAGEMAKER_ENDPOINT,
        "features": [
            "ML Prediction (SageMaker)",
            "AI Insights (Claude Haiku 4.5)",
            "History Tracking (DynamoDB)",
            "Batch Processing (CSV/Excel)",
            "Auto Export (S3)"
        ],
        "endpoints": {
            "/predict": "Single prediction",
            "/transaction": "Record transaction",
            "/customer/{id}/history": "Get history",
            "/predict-batch": "Batch prediction",
            "/export-training-data": "Export to S3"
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

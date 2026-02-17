import argparse
import os
import pandas as pd
import pickle
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--n-estimators', type=int, default=100)
    parser.add_argument('--random-state', type=int, default=42)
    parser.add_argument('--model-dir', type=str, default=os.environ.get('SM_MODEL_DIR'))
    parser.add_argument('--train', type=str, default=os.environ.get('SM_CHANNEL_TRAIN'))
    
    args = parser.parse_args()
    
    # Load data
    train_data = pd.read_csv(os.path.join(args.train, 'customer_churn.csv'))
    
    # Prepare features
    feature_columns = ['CreditScore', 'Age', 'Tenure', 'Balance', 'NumOfProducts', 
                       'HasCrCard', 'IsActiveMember', 'EstimatedSalary']
    
    X = train_data[feature_columns]
    y = train_data['Exited']
    
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=args.random_state)
    
    # Train model
    model = RandomForestClassifier(n_estimators=args.n_estimators, random_state=args.random_state)
    model.fit(X_train, y_train)
    
    # Evaluate
    accuracy = model.score(X_test, y_test)
    print(f"Model trained. Accuracy: {accuracy:.4f}")
    
    # Save model
    with open(os.path.join(args.model_dir, 'model.pkl'), 'wb') as f:
        pickle.dump(model, f)
    
    print("Model saved successfully")

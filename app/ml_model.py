import os
import pandas as pd
import numpy as np
import joblib
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import mean_squared_error, r2_score, accuracy_score, f1_score

# Helper to map numerical marks to letter grades
def marks_to_grade(mark):
    if mark >= 85:
        return "A"
    elif mark >= 70:
        return "B"
    elif mark >= 55:
        return "C"
    elif mark >= 40:
        return "D"
    else:
        return "F"

def train_and_evaluate_models(data_path="data/raw_students.csv", models_dir="models"):
    """
    Cleans raw data, trains regression and classification models,
    compares metrics, and saves the best model + scaler.
    """
    os.makedirs(models_dir, exist_ok=True)
    
    # 1. Load Data
    df = pd.read_csv(data_path)
    
    # 2. Data Cleaning
    # Remove duplicates
    df.drop_duplicates(inplace=True)
    
    # Handle missing values
    df["Attendance_Percentage"] = df["Attendance_Percentage"].fillna(df["Attendance_Percentage"].median())
    df["Study_Hours"] = df["Study_Hours"].fillna(df["Study_Hours"].median())
    df["Participation_Score"] = df["Participation_Score"].fillna(df["Participation_Score"].median())
    
    # Save cleaned data
    cleaned_path = os.path.join(os.path.dirname(data_path), "cleaned_students.csv")
    df.to_csv(cleaned_path, index=False)
    
    # 3. Features & Target selection
    feature_cols = ["Attendance_Percentage", "Assignment_Score", "Internal_Marks", "Study_Hours", "Participation_Score"]
    X = df[feature_cols]
    y_reg = df["Semester_Marks"]
    y_clf = df["Risk_Level"]
    
    # 4. Standard Scaling
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    # Save the scaler
    scaler_path = os.path.join(models_dir, "scaler.joblib")
    joblib.dump(scaler, scaler_path)
    
    # 5. Train-Test Split
    X_train, X_test, y_train_reg, y_test_reg = train_test_split(X_scaled, y_reg, test_size=0.2, random_state=42)
    X_train_clf, X_test_clf, y_train_clf, y_test_clf = train_test_split(X_scaled, y_clf, test_size=0.2, random_state=42)
    
    # ====================
    # REGRESSION PIPELINE (Predict Semester Marks / Grade)
    # ====================
    lr = LinearRegression()
    rf = RandomForestRegressor(n_estimators=100, random_state=42)
    
    lr.fit(X_train, y_train_reg)
    rf.fit(X_train, y_train_reg)
    
    y_pred_lr = lr.predict(X_test)
    y_pred_rf = rf.predict(X_test)
    
    lr_r2, lr_rmse = r2_score(y_test_reg, y_pred_lr), np.sqrt(mean_squared_error(y_test_reg, y_pred_lr))
    rf_r2, rf_rmse = r2_score(y_test_reg, y_pred_rf), np.sqrt(mean_squared_error(y_test_reg, y_pred_rf))
    
    # Choose best regressor based on R2 Score
    if rf_r2 >= lr_r2:
        best_reg = rf
        best_reg_name = "Random Forest Regressor"
        reg_r2, reg_rmse = rf_r2, rf_rmse
    else:
        best_reg = lr
        best_reg_name = "Linear Regression"
        reg_r2, reg_rmse = lr_r2, lr_rmse
        
    reg_path = os.path.join(models_dir, "grade_predictor.joblib")
    joblib.dump(best_reg, reg_path)
    
    # ====================
    # CLASSIFICATION PIPELINE (Predict Risk Level)
    # ====================
    dt = DecisionTreeClassifier(max_depth=5, random_state=42)
    log_reg = LogisticRegression(max_iter=1000, random_state=42)
    
    dt.fit(X_train_clf, y_train_clf)
    log_reg.fit(X_train_clf, y_train_clf)
    
    y_pred_dt = dt.predict(X_test_clf)
    y_pred_log = log_reg.predict(X_test_clf)
    
    dt_acc = accuracy_score(y_test_clf, y_pred_dt)
    dt_f1 = f1_score(y_test_clf, y_pred_dt, average="weighted")
    log_acc = accuracy_score(y_test_clf, y_pred_log)
    log_f1 = f1_score(y_test_clf, y_pred_log, average="weighted")
    
    # Choose best classifier based on F1 Score
    if dt_f1 >= log_f1:
        best_clf = dt
        best_clf_name = "Decision Tree Classifier"
        clf_acc, clf_f1 = dt_acc, dt_f1
    else:
        best_clf = log_reg
        best_clf_name = "Logistic Regression Classifier"
        clf_acc, clf_f1 = log_acc, log_f1
        
    clf_path = os.path.join(models_dir, "risk_classifier.joblib")
    joblib.dump(best_clf, clf_path)
    
    metrics = {
        "regressor": {
            "name": best_reg_name,
            "r2": float(reg_r2),
            "rmse": float(reg_rmse),
            "lr_r2": float(lr_r2),
            "lr_rmse": float(lr_rmse),
            "rf_r2": float(rf_r2),
            "rf_rmse": float(rf_rmse)
        },
        "classifier": {
            "name": best_clf_name,
            "accuracy": float(clf_acc),
            "f1_score": float(clf_f1),
            "dt_accuracy": float(dt_acc),
            "dt_f1": float(dt_f1),
            "log_accuracy": float(log_acc),
            "log_f1": float(log_f1)
        }
    }
    
    # Save metrics JSON for access via UI
    import json
    metrics_path = os.path.join(models_dir, "metrics.json")
    with open(metrics_path, "w") as f:
        json.dump(metrics, f, indent=4)
        
    print(f"Models trained and saved in {models_dir}.")
    print(f"Best Regressor: {best_reg_name} (R2={reg_r2:.4f}, RMSE={reg_rmse:.4f})")
    print(f"Best Classifier: {best_clf_name} (Accuracy={clf_acc:.4f}, F1={clf_f1:.4f})")
    
    return metrics

def predict_single(attendance, assignment, internals, study_hours, participation, models_dir="models"):
    """
    Performs predictions for a single student based on input parameters.
    """
    scaler_path = os.path.join(models_dir, "scaler.joblib")
    reg_path = os.path.join(models_dir, "grade_predictor.joblib")
    clf_path = os.path.join(models_dir, "risk_classifier.joblib")
    
    if not (os.path.exists(scaler_path) and os.path.exists(reg_path) and os.path.exists(clf_path)):
        return {
            "error": "ML Models not fully trained or files missing. Please run seed.py to train models."
        }
        
    scaler = joblib.load(scaler_path)
    regressor = joblib.load(reg_path)
    classifier = joblib.load(clf_path)
    
    # Reshape input data
    input_data = np.array([[attendance, assignment, internals, study_hours, participation]])
    input_scaled = scaler.transform(input_data)
    
    # Predict Numerical Marks and Classification Risk Category
    predicted_marks = float(regressor.predict(input_scaled)[0])
    predicted_marks = np.clip(predicted_marks, 0.0, 100.0)
    
    predicted_grade = marks_to_grade(predicted_marks)
    predicted_risk = str(classifier.predict(input_scaled)[0])
    
    return {
        "predicted_semester_marks": round(predicted_marks, 2),
        "predicted_grade": predicted_grade,
        "predicted_risk_level": predicted_risk
    }

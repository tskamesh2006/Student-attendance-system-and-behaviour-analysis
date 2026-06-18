import unittest
import os
import shutil
import pandas as pd
import numpy as np
from app.ml_model import train_and_evaluate_models, predict_single

class StudentAnalyticsMLTestCase(unittest.TestCase):
    def setUp(self):
        # Create temp directory for testing models & data
        self.test_dir = "temp_test_ml"
        os.makedirs(self.test_dir, exist_ok=True)
        self.data_path = os.path.join(self.test_dir, "test_raw.csv")
        self.models_dir = os.path.join(self.test_dir, "models")
        
        # Generate raw dummy data
        np.random.seed(42)
        n = 50
        df = pd.DataFrame({
            "Student_ID": [f"STU{1000+i}" for i in range(n)],
            "Name": [f"Student {i}" for i in range(n)],
            "Department": ["Computer Science"] * n,
            "Year": [1] * n,
            "Attendance_Percentage": np.random.uniform(70, 100, n),
            "Assignment_Score": np.random.uniform(60, 100, n),
            "Internal_Marks": np.random.uniform(50, 100, n),
            "Semester_Marks": np.random.uniform(50, 100, n),
            "Study_Hours": np.random.uniform(5, 25, n),
            "Participation_Score": np.random.uniform(50, 100, n),
            "Final_Grade": np.random.choice(["A", "B", "C", "D", "F"], n),
            "Risk_Level": np.random.choice(["Excellent", "Good", "Average", "At Risk"], n)
        })
        
        df.to_csv(self.data_path, index=False)
        
    def tearDown(self):
        # Clean up files
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)
            
    def test_ml_pipeline_and_serialization(self):
        """Verify model training, metrics creation, and file outputs."""
        metrics = train_and_evaluate_models(data_path=self.data_path, models_dir=self.models_dir)
        
        # Assert metrics are computed
        self.assertIn("regressor", metrics)
        self.assertIn("classifier", metrics)
        self.assertIn("r2", metrics["regressor"])
        self.assertIn("accuracy", metrics["classifier"])
        
        # Assert model files exist
        self.assertTrue(os.path.exists(os.path.join(self.models_dir, "scaler.joblib")))
        self.assertTrue(os.path.exists(os.path.join(self.models_dir, "grade_predictor.joblib")))
        self.assertTrue(os.path.exists(os.path.join(self.models_dir, "risk_classifier.joblib")))
        self.assertTrue(os.path.exists(os.path.join(self.models_dir, "metrics.json")))
        
    def test_predictor_hook(self):
        """Verify that single student prediction executes and maps fields correctly."""
        # Train first to generate joblibs
        train_and_evaluate_models(data_path=self.data_path, models_dir=self.models_dir)
        
        # Call single prediction
        result = predict_single(
            attendance=85.0,
            assignment=80.0,
            internals=75.0,
            study_hours=15.0,
            participation=80.0,
            models_dir=self.models_dir
        )
        
        # Validate returned fields
        self.assertIn("predicted_semester_marks", result)
        self.assertIn("predicted_grade", result)
        self.assertIn("predicted_risk_level", result)
        self.assertTrue(0.0 <= result["predicted_semester_marks"] <= 100.0)
        self.assertIn(result["predicted_grade"], ["A", "B", "C", "D", "F"])

if __name__ == '__main__':
    unittest.main()

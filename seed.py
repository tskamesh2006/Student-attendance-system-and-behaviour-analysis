import os
import pandas as pd
import numpy as np
from app import create_app, db
from app.models import Student, User
from app.analytics import calculate_opi, calculate_productivity, calculate_engagement
from app.ml_model import train_and_evaluate_models
from generate_data import generate_student_dataset

def seed_database():
    print("--- Starting Database Seeding & Model Training ---")
    
    # 1. Generate Raw CSV dataset
    raw_csv_path = "data/raw_students.csv"
    if not os.path.exists(raw_csv_path):
        print("Raw CSV not found. Generating synthetic dataset...")
        generate_student_dataset(n_students=300, output_path=raw_csv_path)
    else:
        print("Found existing raw dataset.")
        
    # 2. Train and evaluate models on raw CSV (this script also outputs cleaned CSV)
    print("Training ML Models...")
    metrics = train_and_evaluate_models(data_path=raw_csv_path, models_dir="models")
    print(f"ML Pipeline Complete. Models saved. R2 Score: {metrics['regressor']['r2']:.4f}")
    
    # 3. Read Cleaned Data
    cleaned_csv_path = "data/cleaned_students.csv"
    if not os.path.exists(cleaned_csv_path):
        raise FileNotFoundError("Cleaned students CSV was not created during model training.")
        
    df = pd.read_csv(cleaned_csv_path)
    print(f"Loaded {len(df)} cleaned records for database seeding.")
    
    # 4. Create Flask app and seed DB
    app = create_app()
    with app.app_context():
        # Clear existing students to avoid duplicates
        print("Clearing old records from the database...")
        db.session.query(Student).delete()
        db.session.commit()
        
        print("Seeding students table...")
        students_to_add = []
        for index, row in df.iterrows():
            # Calculate Scores
            attendance = float(row["Attendance_Percentage"])
            assignment = float(row["Assignment_Score"])
            internals = float(row["Internal_Marks"])
            semester = float(row["Semester_Marks"])
            study = float(row["Study_Hours"])
            participation = float(row["Participation_Score"])
            
            # Academic is represented by Semester_Marks
            opi_val = calculate_opi(attendance, assignment, semester)
            prod_val = calculate_productivity(attendance, assignment, participation, study)
            eng_val = calculate_engagement(attendance, assignment, participation)
            
            student = Student(
                student_id=row["Student_ID"],
                name=row["Name"],
                department=row["Department"],
                year=int(row["Year"]),
                attendance_percentage=attendance,
                assignment_score=assignment,
                internal_marks=internals,
                semester_marks=semester,
                study_hours=study,
                participation_score=participation,
                final_grade=row["Final_Grade"],
                risk_level=row["Risk_Level"],
                opi=opi_val,
                productivity_score=prod_val,
                engagement_score=eng_val
            )
            students_to_add.append(student)
            
        # Bulk save
        db.session.bulk_save_objects(students_to_add)
        db.session.commit()
        
        total_seeded = Student.query.count()
        print(f"Seeding completed successfully! Total students in DB: {total_seeded}")
        print("--------------------------------------------------")

if __name__ == "__main__":
    seed_database()

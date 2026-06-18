import pandas as pd
import numpy as np
import os

def generate_student_dataset(n_students=300, output_path="data/raw_students.csv"):
    np.random.seed(42)
    
    # List of departments and student names
    departments = ["Computer Science", "Information Technology", "Data Science", "Electronics & Communication", "Electrical Engineering"]
    
    first_names = ["Aarav", "Aditya", "Amit", "Ananya", "Arjun", "Deepak", "Divya", "Ganesh", "Harish", "Ishaan", 
                   "Karthik", "Kavya", "Madhav", "Neha", "Nikhil", "Pooja", "Rahul", "Riya", "Sanjay", "Siddharth",
                   "Sneha", "Vikram", "Abhishek", "Aishwarya", "Alok", "Anjali", "Bhavna", "Chaitanya", "Gaurav", "Jyothi",
                   "Kiran", "Manoj", "Meera", "Nisha", "Pranav", "Priyanka", "Rajesh", "Sandeep", "Shruti", "Varun"]
    
    last_names = ["Sharma", "Verma", "Gupta", "Nair", "Iyer", "Patel", "Reddy", "Rao", "Joshi", "Mishra",
                  "Kumar", "Singh", "Das", "Choudhury", "Bose", "Sen", "Pillai", "Shetty", "Mehta", "Deshmukh",
                  "Kulkarni", "Prasad", "Sinha", "Trivedi", "Pandey", "Naidu", "Menon", "Bhat", "Hegde", "Somani"]
    
    # Generate names and IDs
    names = []
    student_ids = []
    for i in range(1, n_students + 1):
        fn = np.random.choice(first_names)
        ln = np.random.choice(last_names)
        names.append(f"{fn} {ln}")
        student_ids.append(f"STU{1000 + i}")
    
    # Generate departments and years
    dept_choices = np.random.choice(departments, size=n_students)
    years = np.random.choice([1, 2, 3, 4], size=n_students, p=[0.28, 0.26, 0.24, 0.22])
    
    # Define features based on study hours (latent factor for performance)
    # Study hours per week (normal distribution centered around 12 hours)
    study_hours = np.random.normal(loc=12, scale=4, size=n_students)
    study_hours = np.clip(study_hours, 2, 30) # min 2 hours, max 30 hours
    
    # Attendance: high correlation with study hours, centered around 82%
    attendance = 65 + 1.2 * study_hours + np.random.normal(loc=0, scale=6, size=n_students)
    attendance = np.clip(attendance, 50, 100) # attendance range 50% - 100%
    
    # Participation score (out of 100): correlated with attendance and study hours
    participation = 40 + 1.5 * study_hours + 0.25 * attendance + np.random.normal(loc=0, scale=8, size=n_students)
    participation = np.clip(participation, 30, 100)
    
    # Assignment score (out of 100): correlated with study hours and attendance
    assignment = 45 + 1.3 * study_hours + 0.2 * attendance + np.random.normal(loc=0, scale=7, size=n_students)
    assignment = np.clip(assignment, 40, 100)
    
    # Internal Marks (out of 100): correlated with study hours, attendance, and assignment
    internal_marks = 30 + 1.5 * study_hours + 0.15 * attendance + 0.2 * assignment + np.random.normal(loc=0, scale=5, size=n_students)
    internal_marks = np.clip(internal_marks, 40, 100)
    
    # Semester Marks (out of 100): highly correlated with study hours, internals, and attendance
    semester_marks = 25 + 2.0 * study_hours + 0.3 * internal_marks + 0.15 * attendance + np.random.normal(loc=0, scale=6, size=n_students)
    semester_marks = np.clip(semester_marks, 30, 100)
    
    # Map semester marks to Final Grade
    # Final Grade: A, B, C, D, F
    grades = []
    for mark in semester_marks:
        if mark >= 85:
            grades.append("A")
        elif mark >= 70:
            grades.append("B")
        elif mark >= 55:
            grades.append("C")
        elif mark >= 40:
            grades.append("D")
        else:
            grades.append("F")
            
    # Overall Performance Index (OPI)
    # Formula: OPI = (0.3 * Attendance) + (0.3 * Assignment) + (0.4 * Academic Score)
    # Let Academic Score be Semester Marks
    opi = 0.3 * attendance + 0.3 * assignment + 0.4 * semester_marks
    
    # Risk Level
    # Categories: Excellent, Good, Average, At Risk
    risk_levels = []
    for i in range(n_students):
        att = attendance[i]
        sem = semester_marks[i]
        o = opi[i]
        
        # Risk heuristics
        if att < 75 or sem < 45 or o < 50:
            risk_levels.append("At Risk")
        elif o >= 82:
            risk_levels.append("Excellent")
        elif o >= 65:
            risk_levels.append("Good")
        else:
            risk_levels.append("Average")
            
    # Round metrics for readability
    attendance = np.round(attendance, 1)
    assignment = np.round(assignment, 1)
    internal_marks = np.round(internal_marks, 1)
    semester_marks = np.round(semester_marks, 1)
    study_hours = np.round(study_hours, 1)
    participation = np.round(participation, 1)
    
    # Create DataFrame
    df = pd.DataFrame({
        "Student_ID": student_ids,
        "Name": names,
        "Department": dept_choices,
        "Year": years,
        "Attendance_Percentage": attendance,
        "Assignment_Score": assignment,
        "Internal_Marks": internal_marks,
        "Semester_Marks": semester_marks,
        "Study_Hours": study_hours,
        "Participation_Score": participation,
        "Final_Grade": grades,
        "Risk_Level": risk_levels
    })
    
    # Introduce some synthetic duplicates and missing values to simulate a real data cleaning scenario
    # (We will resolve these in the pre-processing phase of our pipeline)
    # 1. 2 duplicate student profiles
    dup1 = df.iloc[10].copy()
    dup2 = df.iloc[50].copy()
    df = pd.concat([df, pd.DataFrame([dup1, dup2])], ignore_index=True)
    
    # 2. Add some missing values (NaN) in Attendance, Study_Hours, and Participation_Score
    df.loc[15, "Attendance_Percentage"] = np.nan
    df.loc[25, "Study_Hours"] = np.nan
    df.loc[35, "Participation_Score"] = np.nan
    
    # Make sure output directory exists
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # Write to CSV
    df.to_csv(output_path, index=False)
    print(f"Generated student dataset with {len(df)} records at: {output_path}")

if __name__ == "__main__":
    generate_student_dataset()

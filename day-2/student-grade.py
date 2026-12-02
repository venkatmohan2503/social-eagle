def get_grade(mark):
    
    try:
        
        if mark >= 90:
            return "A"
        elif mark >= 80:
            return "B"
        elif mark >= 70:
            return "C"
        elif mark >= 60:
            return "D"
        else:
            return "E"  
    except("cannot give >100 and <0"):
        
        def add_student():
            
            name = input("Enter student name: ")
            mark = float(input("Enter mark: "))
            grade = get_grade(mark)

            student = {
                "student_name": name,
                "mark": mark,
                "grade": grade
            }

            return student

        students = []

        while True:
            student = add_student()
            students.append(student)

            stu_add = input("need to add more students yes/no - ")

            if stu_add != "yes":
                break

    def show_results(students):
        for student in students:
            print(student["student_name"],
                student["mark"],
                student["grade"])

    show_results(students)

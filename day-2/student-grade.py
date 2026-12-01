def add_student():
    student_name = input("enter student name - ")
    english_mark = float(input("enter english mark - "))
    maths_mark = float(input("enter maths mark - "))
    science_mark = float(input("enter science mark - "))
    
    average = (english_mark+maths_mark+science_mark)/3
    print(f"{student_name}'s average: {average:.2f}")
    
    if average > 80:
        print(f"{student_name} is grade A")
        
    elif  70 < average <80:
        print(f"{student_name} is grade B")
        
    else:
        print(f"{student_name} is grade C")
        

add_student()
    
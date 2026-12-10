#create sample file for data ingestion

text = "*** Langchain is a framework use to build GENAI applications.  It helps to connect large languate models"
with open("sample.txt", "w") as f:
    f.write(text)
    
print("Text file got created")
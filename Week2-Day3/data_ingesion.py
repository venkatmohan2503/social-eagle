from langchain_community.document_loaders import TextLoader

my_text = TextLoader("sample.txt")
loaded_text = my_text.load()

print("number of documents -", len(loaded_text))
print("content - ")
print(loaded_text[0].page_content)


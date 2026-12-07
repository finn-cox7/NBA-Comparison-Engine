import kagglehub, os

path = kagglehub.dataset_download("sumitrodatta/nba-aba-baa-stats")
print(path)
print(os.listdir(path))


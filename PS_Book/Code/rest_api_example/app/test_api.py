import requests


ulr = "localhost:5051/login/"

data = {
    "user":"Jan",
    "passwd":"3456gfd"
}

response = requests.post(url= ulr, data=data)

response.raise_for_status()
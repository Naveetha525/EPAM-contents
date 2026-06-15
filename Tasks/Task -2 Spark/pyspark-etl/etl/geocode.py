import requests

class GeoCoder:
    def __init__(self, api_key):
        self.api_key = api_key

    def get_lat_lon(self, hotel_name, address):
        url = f"https://api.opencagedata.com/geocode/v1/json?q={address}&key={self.api_key}"

        response = requests.get(url).json()

        if response['results']:
            lat = response['results'][0]['geometry']['lat']
            lon = response['results'][0]['geometry']['lng']
            return lat, lon
        
        return None, None
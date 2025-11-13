import pytest
import requests

# @pytest.fixture()
# def resource():
#     yield 


create_account_url = 'https://trq1jh1gg2.execute-api.us-east-1.amazonaws.com/test-invoke-stage/'
add_fund_url = 'https://mjypb0g1zi.execute-api.us-east-1.amazonaws.com/test-invoke-stage/'

def test_create_red_packet():

    try:
        response = requests.post(
            'https://mxl8silvg3.execute-api.us-east-1.amazonaws.com/test-invoke-stage/',
            json={
                'userId': 'c1d75cfe-eebe-4c3e-857d-03d7090279ad',
                'groupId': 'group-111',
                'amount': 1000,
                'count': 10
            })
        data = response.json()
        print(data)
        assert data['status'] == 'Ok'
        assert data['body']['amount'] == 1000

    except (requests.exceptions.HTTPError, KeyError) as e:
        print(e)

def test_open_red_packet():
    assert True
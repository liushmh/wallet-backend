import boto3
import json
import csv
import time

client = boto3.client('lambda')

'''
strPayload = json.dumps({
    'body':json.dumps({
    'accountId': 'c1d75cfe-eebe-4c3e-857d-03d7090279ad',
    'amount': 10,
    'action': 'refund'
    })
})


print(strPayload)

response = client.invoke(
    FunctionName=fName,
    # InvocationType='Event',
    Payload=strPayload,
    LogType='Tail')

print(response)
'''
fName = 'serverless-wallet-addfundslambdaED422395-zugJxWQ5i3co'


def readDataFromCsvFile():
    with open('err.csv', 'r') as csvFile:
        reader = csv.reader(csvFile)
        i = 0
        for row in reader:
            print(f"Refunding {i}")
            i = i + 1
            accountId = row[0]
            amount = abs(float(row[3].replace("'","")))
            print("{0}:{1}:{2}".format(accountId, amount,row[8]))
            strPayload = json.dumps({
                'body':json.dumps({
                    'accountId': accountId,
                    'amount': amount,
                    'action': 'refund'
                })
            })

            print(strPayload)

            try:
                response = client.invoke(
                    FunctionName=fName,
                    # InvocationType='Event',
                    Payload=strPayload,
                    LogType='Tail'
                )
                print(response)
            except Exception as e:
                print(f"\nException caught:\n{e}")
                return

            time.sleep(0.200)

readDataFromCsvFile()

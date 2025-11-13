
# Welcome to your CDK Python project!

This is a blank project for CDK development with Python.

The `cdk.json` file tells the CDK Toolkit how to execute your app.

This project is set up like a standard Python project.  The initialization
process also creates a virtualenv within this project, stored under the `.venv`
directory.  To create the virtualenv it assumes that there is a `python3`
(or `python` for Windows) executable in your path with access to the `venv`
package. If for any reason the automatic creation of the virtualenv fails,
you can create the virtualenv manually.

To manually create a virtualenv on MacOS and Linux:

```
$ python3 -m venv .venv
```

After the init process completes and the virtualenv is created, you can use the following
step to activate your virtualenv.

```
$ source .venv/bin/activate
```

If you are a Windows platform, you would activate the virtualenv like this:

```
% .venv\Scripts\activate.bat
```

Once the virtualenv is activated, you can install the required dependencies.

```
$ pip install -r requirements.txt
```

At this point you can now synthesize the CloudFormation template for this code.

```
$ cdk synth
```

To add additional dependencies, for example other CDK libraries, just add
them to your `setup.py` file and rerun the `pip install -r requirements.txt`
command.

## Useful commands

 * `cdk ls`          list all stacks in the app
 * `cdk synth`       emits the synthesized CloudFormation template
 * `cdk deploy`      deploy this stack to your default AWS account/region
 * `cdk diff`        compare deployed stack with current state
 * `cdk docs`        open CDK documentation

Enjoy!

## some test info

```
2022-12-20T16:16:20.146-05:00	[INFO]	2022-12-20T21:16:20.146Z	51bcddab-cdad-43b9-ac5b-9985851deea7	Ion record: $ion_1_0 {qldbStreamArn:"arn:aws:qldb:us-east-1:725294571591:stream/wallet/543ZYbvU8slHzWSLxZFcTp",recordType:"BLOCK_SUMMARY",payload:{blockAddress:{strandId:"Gddt055DiC06YmQy4iLCwt",sequenceNo:10158},transactionId:"JJfdBHQ44OlKCGnMP7QrS7",blockTimestamp:2022-12-20T21:16:18.441Z,blockHash:{{B8kg61IMl/v7VprHH0XUgaslLrEXx4TL92jX+pyo2YU=}},entriesHash:{{vrt/WUECkJsApkHPWAZG7Nb+c6/DGcKxJmzWQ33dSyY=}},previousBlockHash:{{Cx2kAjqJPfvnaQF9g1NXq5iH6Nhi1lT87HmwV02Y/CM=}},entriesHashList:[{{PMSlUR4cYKIFliVoXQ1ZK0l45pmzSVXG0oFzmaZzFdM=}},{{nuNfXePrF+7doib2NfJi0KEVlxaMzjSLlyqzSQNEuzA=}},{{o2YtwVpY88d2Hg6BS141JwFNcr6Z5PT99UrCS3P23hY=}},{{wIrxA6bFS5ZHNzjpzLLmSX3dwb/4R6BZos2YpIKBHKE=}}],transactionInfo:{statements:[{statement:"SELECT count(accountId) as number_of_accounts FROM \"Wallet\" WHERE accountId = ? ",startTime:2022-12-20T21:16:18.293Z,statementDigest:{{ygaZC4hSg+sRTx/CCrDNfKTuQcmjtAPIyOwd9NE3Svs=}}},{statement:"SELECT count(accountId) as number_of_accounts FROM \"Wallet\" WHERE accountId = ? ",startTime:2022-12-20T21:16:18.312Z,statementDigest:{{ourCwbS0L1T7ASFzhKu6I4pJLYRonBg94sG+rTg6OTE=}}},{statement:"SELECT count(id) as number_of_red_packets FROM \"RedPacket\" WHERE id = ? ",startTime:2022-12-20T21:16:18.324Z,statementDigest:{{ep8Dy9UmD9vSRl9b+5DjANgKsUcZxkvpyA+0mowKbz8=}}},{statement:"SELECT * FROM \"RedPacket\" WHERE id = ?",startTime:2022-12-20T21:16:18.342Z,statementDigest:{{cn8egFKmRZ7POyGQ2jnsrntfsuVMAUwr6nbEYX20sII=}}},{statement:"UPDATE \"RedPacket\"  SET amount = ?, num = ? WHERE id = ?",startTime:2022-12-20T21:16:18.354Z,statementDigest:{{1A5eJuNZE81QI2xEjYvO7UlLmNYhvhvHnAKuIRJt9+U=}}},{statement:"UPDATE \"Wallet\" SET balance = balance + ? WHERE accountId = ?",startTime:2022-12-20T21:16:18.369Z,statementDigest:{{dlVuMZAbtHx14SgpLn88YuupjHrRjEfiYNBrAwpDqHg=}}},{statement:"UPDATE \"Wallet\" SET balance = balance - ? WHERE accountId = ?",startTime:2022-12-20T21:16:18.384Z,statementDigest:{{6BcaS2KoEW8FyZY6eHZp6cr6Tlas01k1qSsLHc6OHzw=}}},{statement:"FROM \"RedPacket\" AS r WHERE r.id = ? INSERT INTO r.openUsers VALUE ?",startTime:2022-12-20T21:16:18.399Z,statementDigest:{{ZKIEBrqUQd4uuhepZl6BEKFZpRfM1FjHGuZuLVP/FoQ=}}}],documents:{'1iScDCAdUnFB90UGfk9sZS':{tableName:"RedPacket",tableId:"5EhcbOSFm3D3dOI7aKJ8OK",statements:[4,7]},ElYLWWY7AmFHZbgqEOpKax:{tableName:"Wallet",tableId:"4CpKL5usie5C2eWohjtEvM",statements:[5]},Fi6cGVlH0LpHszEFls6zIe:{tableName:"Wallet",tableId:"4CpKL5usie5C2eWohjtEvM",statements:[6]}}},revisionSummaries:[{hash:{{pF/Pt8PfEaX/IowaGgDgrDboDv5QGu41KB/vEuRTAhM=}},documentId:"1iScDCAdUnFB90UGfk9sZS"},{hash:{{S7vWomkGveefXlHH1Ba+BLVwUmxjC5wDrnNYBfmRg9s=}},documentId:"ElYLWWY7AmFHZbgqEOpKax"},{hash:{{Lz5F5OpBYl10W96EL6v1v0CEme8H7vQPcAVGcaBDnQU=}},documentId:"Fi6cGVlH0LpHszEFls6zIe"}]}}
2022-12-20T16:16:20.147-05:00	[INFO]	2022-12-20T21:16:20.147Z	51bcddab-cdad-43b9-ac5b-9985851deea7	Ion record: $ion_1_0 {qldbStreamArn:"arn:aws:qldb:us-east-1:725294571591:stream/wallet/543ZYbvU8slHzWSLxZFcTp",recordType:"REVISION_DETAILS",payload:{tableInfo:{tableName:"RedPacket",tableId:"5EhcbOSFm3D3dOI7aKJ8OK"},revision:{blockAddress:{strandId:"Gddt055DiC06YmQy4iLCwt",sequenceNo:10158},hash:{{pF/Pt8PfEaX/IowaGgDgrDboDv5QGu41KB/vEuRTAhM=}},data:{id:"53f408f7-be80-410f-973c-67a99f1a892c",initAmount:120,initNum:12,groupId:"group-red-packet-012",status:"open",openUsers:[{accountId:"c25e239d-6fa2-4fe5-9798-1d5bcceae627",amount:112,timestamp:1671570978}],cover:"test cover 121",comments:"test comments 121",timestamp:1671570487,amount:8,num:11},metadata:{id:"1iScDCAdUnFB90UGfk9sZS",version:1,txTime:2022-12-20T21:16:18.416Z,txId:"JJfdBHQ44OlKCGnMP7QrS7"}}}}
2022-12-20T16:16:20.147-05:00	[INFO]	2022-12-20T21:16:20.147Z	51bcddab-cdad-43b9-ac5b-9985851deea7	Test Processing record {'id': '53f408f7-be80-410f-973c-67a99f1a892c', 'initAmount': 120, 'initNum': 12, 'groupId': 'group-red-packet-012', 'status': 'open', 'openUsers': [{'accountId': 'c25e239d-6fa2-4fe5-9798-1d5bcceae627', 'amount': 112, 'timestamp': 1671570978}], 'cover': 'test cover 121', 'comments': 'test comments 121', 'timestamp': 1671570487, 'amount': 8, 'num': 11}
2022-12-20T16:16:20.147-05:00	[INFO]	2022-12-20T21:16:20.147Z	51bcddab-cdad-43b9-ac5b-9985851deea7	Ion record: $ion_1_0 {qldbStreamArn:"arn:aws:qldb:us-east-1:725294571591:stream/wallet/543ZYbvU8slHzWSLxZFcTp",recordType:"REVISION_DETAILS",payload:{tableInfo:{tableName:"Wallet",tableId:"4CpKL5usie5C2eWohjtEvM"},revision:{blockAddress:{strandId:"Gddt055DiC06YmQy4iLCwt",sequenceNo:10158},hash:{{S7vWomkGveefXlHH1Ba+BLVwUmxjC5wDrnNYBfmRg9s=}},data:{accountId:"c25e239d-6fa2-4fe5-9798-1d5bcceae627",balance:9683},metadata:{id:"ElYLWWY7AmFHZbgqEOpKax",version:10,txTime:2022-12-20T21:16:18.416Z,txId:"JJfdBHQ44OlKCGnMP7QrS7"}}}}
```

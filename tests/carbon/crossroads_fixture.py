from tests.carbon.fixture import fixture as original
pipeline='cat /data/big | lower | grep hello > /tmp/result'
def fixture():
    setup,data=original()
    return setup[:16]+['mkdir data','mkdir tmp','cp src /data/big']+['append src /data/big']*7,data

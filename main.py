import pds.peppi as pep

# Connect to PDS
client = pep.PDSRegistryClient()

# Search for Mars data from Curiosity rover
context = pep.Context()
curiosity = context.INSTRUMENT_HOSTS.search("curiosity")[0]

products = pep.Products(client) \
    .has_target("Mars") \
    .has_instrument_host(curiosity.lid) \
    .observationals()

# View first 5 results
for i, product in enumerate(products):
    print(product.id)
    if i >= 4:
        break
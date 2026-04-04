"""
Training data pentru TF-IDF + Naive Bayes categorizer.
~200 exemple de descrieri de tranzactii in romana/engleza cu label-uri.
"""

TRAINING_DATA = [
    # food
    ("McDonald's", "food"), ("KFC comanda", "food"), ("Pizza Hut", "food"),
    ("Uber Eats livrare", "food"), ("Glovo mancare", "food"), ("restaurant Vivo", "food"),
    ("Kaufland plata", "food"), ("Lidl supermarket", "food"), ("Carrefour cumparaturi", "food"),
    ("Penny Market", "food"), ("Metro cash carry", "food"), ("Mega Image", "food"),
    ("cafenea Bob", "food"), ("Starbucks coffee", "food"), ("la mama restaurant", "food"),
    ("shaorma kebab", "food"), ("sushi delivery", "food"), ("pizza calzone", "food"),
    ("Profi market", "food"), ("Selgros", "food"), ("Auchan hipermarket", "food"),
    ("bakery patiserie", "food"), ("grocery store", "food"), ("supermarket plata", "food"),
    ("Bolt Food comanda", "food"), ("lunch masa pranz", "food"), ("cina restaurant", "food"),
    ("bautura suc cafea", "food"), ("Tazz livrare", "food"), ("Brunch weekend", "food"),

    # transport
    ("Uber ride", "transport"), ("Bolt taxi", "transport"), ("STB metrou", "transport"),
    ("RATB CTP bilet", "transport"), ("CFR tren calator", "transport"),
    ("benzina Rompetrol", "transport"), ("MOL carburant", "transport"),
    ("OMV benzinarie", "transport"), ("Petrom full", "transport"),
    ("parcare Parking", "transport"), ("autobuz tren", "transport"),
    ("taxi Olx", "transport"), ("combustibil masina", "transport"),
    ("Wizz Air bilet avion", "transport"), ("Tarom zbor", "transport"),
    ("autostrada rovinieta", "transport"), ("ITP RCA asigurare masina", "transport"),
    ("Cabify ride", "transport"), ("FlixBus autocar", "transport"),
    ("Rentalcars inchiriere", "transport"), ("parcare mall", "transport"),

    # entertainment
    ("Netflix abonament", "entertainment"), ("Spotify premium", "entertainment"),
    ("Steam joc game", "entertainment"), ("Cinema City bilet", "entertainment"),
    ("HBO Max streaming", "entertainment"), ("Deezer muzica", "entertainment"),
    ("Disney Plus", "entertainment"), ("Apple TV", "entertainment"),
    ("PlayStation Store", "entertainment"), ("Epic Games", "entertainment"),
    ("concert bilet", "entertainment"), ("teatru spectacol", "entertainment"),
    ("muzeu intrare", "entertainment"), ("bar club bere", "entertainment"),
    ("bowling karting", "entertainment"), ("escape room", "entertainment"),
    ("parc de distractii", "entertainment"), ("karaoke", "entertainment"),
    ("Twitch subscription", "entertainment"), ("YouTube Premium", "entertainment"),
    ("Amazon Prime Video", "entertainment"), ("joc video online", "entertainment"),

    # health
    ("farmacie Catena", "health"), ("Sensiblu farmacist", "health"),
    ("doctor medic consultatii", "health"), ("spital clinica privata", "health"),
    ("dentist stomatolog", "health"), ("vitamins suplimente", "health"),
    ("World Class abonament", "health"), ("sala fitness gym", "health"),
    ("analize laborator Synevo", "health"), ("Regina Maria consultatie", "health"),
    ("Medlife analize", "health"), ("optician ochelari", "health"),
    ("kinetoterapie masaj", "health"), ("yoga pilates", "health"),
    ("running trail inscrierie", "health"), ("sport echipament", "health"),
    ("asigurare sanatate", "health"), ("RaZident medical", "health"),

    # shopping
    ("Zara haine", "shopping"), ("H&M fashion", "shopping"),
    ("eMAG comanda", "shopping"), ("Altex electronice", "shopping"),
    ("Amazon Romania", "shopping"), ("IKEA mobila", "shopping"),
    ("Decathlon sport", "shopping"), ("CCC pantofi", "shopping"),
    ("Flanco electrocasnice", "shopping"), ("OLX cumparare", "shopping"),
    ("Answear online fashion", "shopping"), ("FashionDays", "shopping"),
    ("rezervare produs online", "shopping"), ("haine accesorii", "shopping"),
    ("parfum cosmetice", "shopping"), ("Douglas beauty", "shopping"),
    ("librarie carti", "shopping"), ("Humanitas carte", "shopping"),
    ("cadou gift card", "shopping"), ("bijuterie inel", "shopping"),
    ("Dedeman bricolaj", "shopping"), ("Hornbach materiale", "shopping"),

    # utilities
    ("RCS RDS internet", "utilities"), ("Digi Romania", "utilities"),
    ("Orange factura telefon", "utilities"), ("Vodafone abonament", "utilities"),
    ("Telekom factura", "utilities"), ("Electrica curent", "utilities"),
    ("EON gaz factura", "utilities"), ("Engie Romania", "utilities"),
    ("Apa Nova factura", "utilities"), ("RADET termoficare", "utilities"),
    ("internet fix abonament", "utilities"), ("telefonie mobila", "utilities"),
    ("TV cablu satelit", "utilities"), ("plata intretinere bloc", "utilities"),
    ("taxa gunoi salubritate", "utilities"), ("abonament cloud storage", "utilities"),

    # rent
    ("chirie luna platit", "rent"), ("rent apartament", "rent"),
    ("cazare hotel booking", "rent"), ("Airbnb inchiriere", "rent"),
    ("chiria lunara transfer", "rent"), ("depozit garantie", "rent"),
    ("regiei administratie bloc", "rent"),

    # savings
    ("economii depozit bancar", "savings"), ("transfer economii", "savings"),
    ("investitie fond", "savings"), ("depozit termen fix", "savings"),
    ("ETF actiuni tranzactionare", "savings"), ("economisire obiectiv", "savings"),

    # other
    ("transfer bancar", "other"), ("plata diverse", "other"),
    ("comision bancar", "other"), ("retragere ATM", "other"),
    ("taxa impozit", "other"), ("primarie taxa", "other"),
]

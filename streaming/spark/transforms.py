# -*- coding: utf-8 -*-
"""Cleaning rules from python/scripts/01_clean_dataco.py, rewritten for Spark."""
from itertools import chain
from pyspark.sql import functions as F

# (raw column, clean column, Spark type)
COLUMNS = [('Order Id', 'Order ID', 'long'), ('Order Item Id', 'Order Item ID', 'long'), ('Customer Id', 'Customer ID', 'long'), ('Product Card Id', 'Product ID', 'long'), ('Product Category Id', 'Category ID', 'long'), ('Department Id', 'Department ID', 'long'), ('Customer Segment', 'Customer Segment', 'string'), ('Product Name', 'Product', 'string'), ('Category Name', 'Category', 'string'), ('Department Name', 'Department', 'string'), ('Market', 'Market', 'string'), ('Order Region', 'Region', 'string'), ('Order Country', 'Country', 'string'), ('Order State', 'Order State', 'string'), ('Order City', 'Order City', 'string'), ('Shipping Mode', 'Shipping Mode', 'string'), ('Type', 'Payment Type', 'string'), ('Order Status', 'Order Status', 'string'), ('Delivery Status', 'Delivery Status', 'string'), ('Customer Country', 'Customer Country', 'string'), ('Customer City', 'Customer City', 'string'), ('Customer State', 'Customer State', 'string'), ('Days for shipment (scheduled)', 'Shipping Days Scheduled', 'int'), ('Days for shipping (real)', 'Shipping Days Actual', 'int'), ('Late_delivery_risk', 'Late Delivery Risk', 'int'), ('Order Item Quantity', 'Quantity', 'int'), ('Order Item Product Price', 'Unit Price', 'decimal(14,2)'), ('Sales', 'Gross Sales', 'decimal(14,2)'), ('Order Item Discount', 'Discount Amount', 'decimal(14,2)'), ('Order Item Total', 'Net Sales', 'decimal(14,2)'), ('Benefit per order', 'Benefit', 'decimal(14,2)'), ('Order Item Discount Rate', 'Discount Rate', 'double'), ('Order Item Profit Ratio', 'Benefit Ratio', 'double'), ('Latitude', 'Store Latitude', 'double'), ('Longitude', 'Store Longitude', 'double')]
COUNTRY_EN = {'Afganistán': 'Afghanistan', 'Alemania': 'Germany', 'Arabia Saudí': 'Saudi Arabia', 'Argelia': 'Algeria', 'Azerbaiyán': 'Azerbaijan', 'Bangladés': 'Bangladesh', 'Baréin': 'Bahrain', 'Belice': 'Belize', 'Benín': 'Benin', 'Bielorrusia': 'Belarus', 'Bosnia y Herzegovina': 'Bosnia and Herzegovina', 'Botsuana': 'Botswana', 'Brasil': 'Brazil', 'Bután': 'Bhutan', 'Bélgica': 'Belgium', 'Camboya': 'Cambodia', 'Camerún': 'Cameroon', 'Chipre': 'Cyprus', 'Corea del Sur': 'South Korea', 'Costa de Marfil': "Côte d'Ivoire", 'Croacia': 'Croatia', 'Dinamarca': 'Denmark', 'Egipto': 'Egypt', 'Emiratos Árabes Unidos': 'United Arab Emirates', 'Eslovaquia': 'Slovakia', 'Eslovenia': 'Slovenia', 'España': 'Spain', 'Estados Unidos': 'United States', 'Etiopía': 'Ethiopia', 'Filipinas': 'Philippines', 'Finlandia': 'Finland', 'Francia': 'France', 'Gabón': 'Gabon', 'Grecia': 'Greece', 'Guadalupe': 'Guadeloupe', 'Guayana Francesa': 'French Guiana', 'Guinea Ecuatorial': 'Equatorial Guinea', 'Haití': 'Haiti', 'Hungría': 'Hungary', 'Irak': 'Iraq', 'Irlanda': 'Ireland', 'Irán': 'Iran', 'Italia': 'Italy', 'Japón': 'Japan', 'Jordania': 'Jordan', 'Kazajistán': 'Kazakhstan', 'Kenia': 'Kenya', 'Kirguistán': 'Kyrgyzstan', 'Lesoto': 'Lesotho', 'Libia': 'Libya', 'Lituania': 'Lithuania', 'Luxemburgo': 'Luxembourg', 'Líbano': 'Lebanon', 'Macedonia': 'North Macedonia', 'Malasia': 'Malaysia', 'Marruecos': 'Morocco', 'Martinica': 'Martinique', 'Moldavia': 'Moldova', 'Myanmar (Birmania)': 'Myanmar', 'México': 'Mexico', 'Noruega': 'Norway', 'Nueva Zelanda': 'New Zealand', 'Níger': 'Niger', 'Omán': 'Oman', 'Pakistán': 'Pakistan', 'Panamá': 'Panama', 'Papúa Nueva Guinea': 'Papua New Guinea', 'Países Bajos': 'Netherlands', 'Perú': 'Peru', 'Polonia': 'Poland', 'Reino Unido': 'United Kingdom', 'República Centroafricana': 'Central African Republic', 'República Checa': 'Czech Republic', 'República Democrática del Congo': 'Democratic Republic of the Congo', 'República Dominicana': 'Dominican Republic', 'República de Gambia': 'Gambia', 'República del Congo': 'Republic of the Congo', 'Ruanda': 'Rwanda', 'Rumania': 'Romania', 'Rusia': 'Russia', 'Sierra Leona': 'Sierra Leone', 'Singapur': 'Singapore', 'Siria': 'Syria', 'Suazilandia': 'Eswatini', 'SudAfrica': 'South Africa', 'Sudán': 'Sudan', 'Sudán del Sur': 'South Sudan', 'Suecia': 'Sweden', 'Suiza': 'Switzerland', 'Surinam': 'Suriname', 'Sáhara Occidental': 'Western Sahara', 'Tailandia': 'Thailand', 'Taiwán': 'Taiwan', 'Tayikistán': 'Tajikistan', 'Trinidad y Tobago': 'Trinidad and Tobago', 'Turkmenistán': 'Turkmenistan', 'Turquía': 'Turkey', 'Túnez': 'Tunisia', 'Ucrania': 'Ukraine', 'Uzbekistán': 'Uzbekistan', 'Yibuti': 'Djibouti', 'Zimbabue': 'Zimbabwe'}


def parse(df, fields):
    """Turn a Kafka 'value' column (JSON text) into one string column per field."""
    m = F.from_json(F.col("value").cast("string"), "map<string,string>")
    return df.select(m.alias("m")).select([F.col("m").getItem(f).alias(f) for f in fields])


def clean_orders(kafka_df):
    raw = parse(kafka_df, [c[0] for c in COLUMNS] + ["order date (DateOrders)", "shipping date (DateOrders)"])
    text = lambda c: F.trim(F.regexp_replace(F.col(c), r"\s+", " "))
    df = raw.select(
        [text(r).cast(t).alias(o) for r, o, t in COLUMNS]
        + [F.to_timestamp("order date (DateOrders)", "M/d/yyyy H:mm").alias("Order DateTime"),
           F.to_timestamp("shipping date (DateOrders)", "M/d/yyyy H:mm").alias("Ship DateTime")])
    lookup = F.create_map([F.lit(x) for x in chain(*COUNTRY_EN.items())])
    return (df.dropna(subset=["Order ID", "Order Item ID", "Order DateTime"])
        .withColumn("Country", F.coalesce(lookup[F.col("Country")], F.col("Country")))
        .withColumn("Customer Country", F.regexp_replace("Customer Country", r"^EE\. UU\.$", "United States"))
        .withColumn("Order Date", F.to_date("Order DateTime"))
        .withColumn("Ship Date", F.to_date("Ship DateTime"))
        .withColumn("Shipping Delay Days", F.col("Shipping Days Actual") - F.col("Shipping Days Scheduled"))
        .withColumn("Full Structure Period", F.when(F.col("Order Date") < F.lit("2017-10-01"), "Jan 2015 - Sep 2017").otherwise("Oct 2017 - Jan 2018"))
        .withColumn("Customer State Invalid", ~F.col("Customer State").rlike("^[A-Z]{2}$")))


def clean_risk(kafka_df):
    d = parse(kafka_df, ["Order ID", "predicted_probability", "predicted_late_risk", "risk_band"])
    return d.select(F.col("Order ID").cast("long").alias("Order ID"),
                    F.col("predicted_probability").cast("double").alias("Predicted Probability"),
                    F.col("predicted_late_risk").cast("int").alias("Predicted Late Risk"),
                    F.col("risk_band").alias("Risk Band"))


def clean_shipping(kafka_df):
    d = parse(kafka_df, ["Shipping Mode", "Mode Scheduled Days"])
    return d.select("Shipping Mode", F.col("Mode Scheduled Days").cast("int").alias("Mode Scheduled Days"))

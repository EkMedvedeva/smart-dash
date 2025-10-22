from datetime import datetime, timezone
import time

# Base class for individual choice items
class ChoiceItem:
    def __init__(self, name):
        self.name = name

# Metaclass for creating choice enumerations
class ChoiceMeta(type):
    def __new__(cls, name, bases, namespace):
        choices = []
        choice_lookup = {}
        for key, value in namespace.items():
            if isinstance(value, ChoiceItem):
                item_id = len(choices)
                choices.append(value)
                choice_lookup[value.name] = item_id
        namespace['CHOICES'] = choices
        namespace['CHOICE_LOOKUP'] = choice_lookup
        return super().__new__(cls, name, bases, namespace)

# Base class for all choice enumerations
class Choice(metaclass=ChoiceMeta):
    @classmethod
    def parse(cls, value):
        value = value.strip()
        return cls.CHOICE_LOOKUP[value]

# Enum-like classes representing categorical values
class TransactionType(Choice):
    DEBIT = ChoiceItem('DEBIT')
    TRANSFER = ChoiceItem('TRANSFER')
    CASH = ChoiceItem('CASH')
    PAYMENT = ChoiceItem('PAYMENT')
    
class DeliveryStatus(Choice):
    ADVANCE = ChoiceItem('Advance shipping')
    LATE = ChoiceItem('Late delivery')
    ON_TIME = ChoiceItem('Shipping on time')
    CANCELED = ChoiceItem('Shipping canceled')

class LateDeliveryRisk(Choice):
    ON_TIME = ChoiceItem('0')
    LATE = ChoiceItem('1')

class CustomerGeography(Choice):
    USA = ChoiceItem('EE. UU.')
    PUERTO_RICO = ChoiceItem('Puerto Rico')

class CustomerType(Choice):
    CONSUMER = ChoiceItem('Consumer')
    HOME_OFFICE = ChoiceItem('Home Office')
    CORPORATE = ChoiceItem('Corporate')

class Market(Choice):
    PACIFIC_ASIA = ChoiceItem('Pacific Asia')
    USCA = ChoiceItem('USCA')
    AFRICA = ChoiceItem('Africa') 
    EUROPE = ChoiceItem('Europe')
    LATAM = ChoiceItem('LATAM')

class OrderRegion(Choice):
    SOUTHEAST_ASIA = ChoiceItem('Southeast Asia')
    SOUTH_ASIA = ChoiceItem('South Asia')
    EASTERN_ASIA = ChoiceItem('Eastern Asia')
    WEST_ASIA = ChoiceItem('West Asia')
    CENTRAL_ASIA = ChoiceItem('Central Asia')
    OCEANIA = ChoiceItem('Oceania')
    WEST_OF_USA = ChoiceItem('West of USA')
    US_CENTER = ChoiceItem('US Center')
    EAST_OF_USA = ChoiceItem('East of USA')
    SOUTH_OF_USA = ChoiceItem('South of  USA')
    CANADA = ChoiceItem('Canada')
    CENTRAL_AMERICA = ChoiceItem('Central America')
    SOUTH_AMERICA = ChoiceItem('South America')
    CARIBBEAN = ChoiceItem('Caribbean')
    WEST_AFRICA = ChoiceItem('West Africa')
    CENTRAL_AFRICA = ChoiceItem('Central Africa')
    NORTH_AFRICA = ChoiceItem('North Africa')
    EAST_AFRICA = ChoiceItem('East Africa')
    SOUTHERN_AFRICA = ChoiceItem('Southern Africa')
    WESTERN_EUROPE = ChoiceItem('Western Europe')
    NORTHERN_EUROPE = ChoiceItem('Northern Europe')
    SOUTHERN_EUROPE = ChoiceItem('Southern Europe')
    EASTERN_EUROPE = ChoiceItem('Eastern Europe')

class OrderStatus(Choice):
    COMPLETE = ChoiceItem('COMPLETE')
    PENDING = ChoiceItem('PENDING')
    CLOSED = ChoiceItem('CLOSED')
    PENDING_PAYMENT = ChoiceItem('PENDING_PAYMENT')
    CANCELED = ChoiceItem('CANCELED')
    PROCESSING = ChoiceItem('PROCESSING')
    SUSPECTED_FRAUD = ChoiceItem('SUSPECTED_FRAUD')
    ON_HOLD = ChoiceItem('ON_HOLD')
    PAYMENT_REVIEW = ChoiceItem('PAYMENT_REVIEW')

class ProductStatus(Choice):
    AVAILABLE = ChoiceItem('0')
    NOT_AVAILABLE = ChoiceItem('1')    

class ShippingMode(Choice):
    STANDARD_CLASS = ChoiceItem('Standard Class')
    FIRST_CLASS = ChoiceItem('First Class')
    SECOND_CLASS = ChoiceItem('Second Class')
    SAME_DAY = ChoiceItem('Same Day')

# Utility class to convert money values
class Money:
    @staticmethod
    def parse(value):
        return int(round(float(value) * 100))

# Utility class for converting geographical coordinates
class GeoCoordinates:
    @staticmethod
    def parse(value):
        return int(round(float(value) * 10000000))

# Utility class to parse date/time strings into Unix timestamps
class DateTime:
    @staticmethod
    def parse(value):
        date_time = datetime.strptime(value, "%m/%d/%Y %H:%M")
        date_time = date_time.replace(tzinfo=timezone.utc)
        return int(date_time.timestamp())
    
# Serializer for fixed-length UTF-8 strings
class StringSerializer:
    def __init__(self, size):
        self.size = size
    def serialize(self, value):
        if not isinstance(value, str):
            raise Exception(f'Value is of type {type(value)} which is not str')
        encoded = value.encode('utf-8')
        if len(encoded) > self.size:
            raise Exception(f'value length = {len(value)} > {self.size}')
        padded = encoded.ljust(self.size, b'\x00')
        return padded
    def deserialize(self, data):
        if len(data) != self.size:
            raise Exception(f'input length = {len(data)} != {self.size}')
        text = data.decode('utf-8')
        i = text.find('\x00')
        if i >= 0:
            text = text[:i]
        return text

# Serializer for integer values with byte-size control
class IntegerSerializer:
    def __init__(self, size, signed=False):
        self.size = size
        self.signed = signed
    def serialize(self, value):
        if not isinstance(value, int):
            raise Exception(f'Value is of type {type(value)} which is not int')  
        if self.signed:
            bounds = [- 2 ** (self.size*8 - 1), 2 ** (self.size*8 - 1) - 1]
        else:
            bounds = [0, 2 ** (self.size*8) - 1]
        if value < bounds[0]:
            raise Exception(f'value = {value} < {bounds[0]}')
        if value > bounds[1]:
            raise Exception(f'value = {value} > {bounds[1]}')
        return value.to_bytes(self.size, signed=self.signed)
    def deserialize(self, data):
        if len(data) != self.size:
            raise Exception(f'input length = {len(data)} != {self.size}')
        return int.from_bytes(data, signed=self.signed)

# Column definition with type and serialization info
class DataColumn:   
    def __init__(self, name, data_class, serializer):
        self.name = name
        self.data_class = data_class
        self.serializer = serializer

    def parse(self, value):
        if isinstance(value, str):
            value = value.strip()
        if hasattr(self.data_class, 'parse'):
            return self.data_class.parse(value)
        return self.data_class(value)

    def serialize(self, value):
        return self.serializer.serialize(value)
    
    def format(self, value):
        return str(value)

# Metaclass that collects all DataColumn objects inside Row
class RowMeta(type):
    def __new__(cls, name, bases, namespace):
        columns = []
        for key, value in namespace.items():
            if isinstance(value, DataColumn):
                columns.append(value)
        namespace['COLUMNS'] = columns
        return super().__new__(cls, name, bases, namespace)

# Main data row class with all database columns
class Row(metaclass=RowMeta):
    TRANSACTION_TYPE = DataColumn('transaction_type', TransactionType, IntegerSerializer(1))
    ACTUAL_SHIPPING_DAYS = DataColumn('actual_shipping_days', int, IntegerSerializer(1))
    SCHEDULED_SHIPPING_DAYS = DataColumn('scheduled_shipping_days', int, IntegerSerializer(1))
    ORDER_PROFIT = DataColumn('order_profit', Money, IntegerSerializer(4, signed=True))
    SALES_PER_CUSTOMER = DataColumn('sales_per_customer', Money, IntegerSerializer(4, signed=True))
    DELIVERY_STATUS = DataColumn('delivery_status', DeliveryStatus, IntegerSerializer(1))
    LATE_DELIVERY_RISK = DataColumn('late_delivery_risk', LateDeliveryRisk, IntegerSerializer(1))
    CATEGORY_ID = DataColumn('category_id', int, IntegerSerializer(1))
    CATEGORY_NAME = DataColumn('category_name', str, StringSerializer(20))
    CUSTOMER_CITY = DataColumn('customer_city', str, StringSerializer(20))
    CUSTOMER_GEOGRAPHY = DataColumn('customer_geography', CustomerGeography, IntegerSerializer(1))
    CUSTOMER_FIRST_NAME = DataColumn('customer_first_name', str, StringSerializer(11))
    CUSTOMER_LAST_NAME = DataColumn('customer_last_name', str, StringSerializer(12))
    CUSTOMER_ID = DataColumn('customer_id', int, IntegerSerializer(2))
    CUSTOMER_TYPE = DataColumn('customer_type', CustomerType, IntegerSerializer(1))
    CUSTOMER_STATE = DataColumn('customer_state', str, StringSerializer(5))
    CUSTOMER_STATE = DataColumn('customer_street', str, StringSerializer(33))
    CUSTOMER_ZIPCODE = DataColumn('customer_zipcode', str, StringSerializer(5))
    STORE_DEPARTMENT =  DataColumn('store_department', int, IntegerSerializer(1))
    STORE_DEPARTMENT_NAME = DataColumn('store_department_name', str, StringSerializer(17))
    STORE_LATITUDE = DataColumn('store_latitude', GeoCoordinates, IntegerSerializer(4, signed=True))
    STORE_LONGITUDE = DataColumn('store_longitude', GeoCoordinates, IntegerSerializer(4, signed=True))
    MARKET = DataColumn('market', Market, IntegerSerializer(1))
    ORDER_DESTINATION_CITY = DataColumn('order_destination_city', str, StringSerializer(38))
    ORDER_DESTINATION_COUNTRY = DataColumn('order_destination_country', str, StringSerializer(33))
    ORDER_CUSTOMER_ID = DataColumn('order_customer_id', int, IntegerSerializer(2))
    ORDER_DATE = DataColumn('order_date', DateTime, IntegerSerializer(4))
    ORDER_ID = DataColumn('order_id', int, IntegerSerializer(3))
    ORDER_ITEM_CARDPROD_ID = DataColumn('order_item_cardprod_id', int, IntegerSerializer(2))
    ORDER_ITEM_DISCOUNT = DataColumn('order_item_discount', Money, IntegerSerializer(4))
    ORDER_ITEM_DISCOUNT_RATE = DataColumn('order_item_discount_rate', Money, IntegerSerializer(4))
    ORDER_ITEM_ID = DataColumn('order_item_id', int, IntegerSerializer(3))
    ORDER_ITEM_PRODUCT_PRICE = DataColumn('order_item_product_price', Money, IntegerSerializer(4))
    ORDER_ITEM_PROFIT_RATIO = DataColumn('order_item_profit_ratio', Money, IntegerSerializer(4, signed=True))
    ORDER_ITEM_QUANTITY = DataColumn('order_item_quantity', int, IntegerSerializer(1))
    SALES = DataColumn('sales', Money, IntegerSerializer(4))
    ORDER_ITEM_TOTAL = DataColumn('order_item_total', Money, IntegerSerializer(4))
    ORDER_PROFIT_PER_ORDER = DataColumn('order_profit_per_order', Money, IntegerSerializer(4, signed=True))
    ORDER_DELIVERY_REGION = DataColumn('order_delivery_region', OrderRegion, IntegerSerializer(1))
    ORDER_DELIVERY_STATE = DataColumn('order_delivery_state', str, StringSerializer(39))
    ORDER_STATUS = DataColumn('order_status', OrderStatus, IntegerSerializer(1))
    ORDER_ZIPCODE = DataColumn('order_zipcode', str, StringSerializer(5))
    PRODUCT_CARD_ID = DataColumn('product_code', int, IntegerSerializer(2))
    PRODUCT_CATEGORY_ID = DataColumn('product_category_id', int, IntegerSerializer(1))
    PRODUCT_NAME = DataColumn('product_name', str, StringSerializer(48))
    PRODUCT_PRICE = DataColumn('product_price', Money, IntegerSerializer(4))
    PRODUCT_STATUS = DataColumn('product_status', ProductStatus, IntegerSerializer(1))
    SHIPPING_DATE = DataColumn('shipping_date', DateTime, IntegerSerializer(4))
    SHIPPING_MODE = DataColumn('shipping_mode', ShippingMode, IntegerSerializer(1))
    
    def __init__(self, values, validate=False):
        for column, value in zip(self.COLUMNS, values):
            setattr(self, column.name, value)
            if validate:
                column.serialize(value)
                
    def print(self):
        attributes = []
        for column in self.COLUMNS:
            value = getattr(self, column.name)
            attribute = f'{column.name}={repr(value)}'
            attributes.append(attribute)
        print('Row(' + ', '.join(attributes) + ')')

    def convert_to_bytes(self):
        result = bytearray()
        for column in self.COLUMNS:
            value = getattr(self, column.name)
            serialized_value = column.serialize(value)
            result += serialized_value
        return bytes(result)

    @classmethod
    def from_raw(cls, row):
        parsed_values = []
        for column in cls.COLUMNS:
            raw_value = row[column.name]
            parsed_value = column.parse(raw_value)
            parsed_values.append(parsed_value)
        return cls(parsed_values)

    @classmethod
    def from_bytes(cls, data):
        offset = 0
        values = []
        for column in cls.COLUMNS:
            size = column.serializer.size
            column_data = data[offset:offset+size]
            value = column.serializer.deserialize(column_data)
            values.append(value)
            offset += size
        return cls(values)

# Load all database rows from binary file and returns Row objects
def load_rows():
    start_time = time.perf_counter()
    row_size = sum(column.serializer.size for column in Row.COLUMNS)
    rows = []
    with open('output.bin', 'rb') as binary_file:
        while True:
            data = binary_file.read(row_size)
            if len(data) == 0:
                break
            row = Row.from_bytes(data)
            rows.append(row)
    end_time = time.perf_counter()
    print(f'Finished loading rows in {end_time-start_time:.3f} seconds')
    return rows



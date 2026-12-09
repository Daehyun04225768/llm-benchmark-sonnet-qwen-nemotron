CREATE TABLE customers(id INTEGER PRIMARY KEY, name TEXT, city TEXT, grade TEXT);
CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id),
                    order_date TEXT, amount INTEGER, status TEXT);

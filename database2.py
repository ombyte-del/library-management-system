

import mysql.connector


def get_connection():
      connection = mysql.connector.connect(
          host="localhost",
          user="root",
          passwd="Omprakash@720",
          database="library_inventory"
      )
      return connection
if __name__ == "__main__":
         connection = get_connection()
         if connection.is_connected():
                    print("connetion is successful")
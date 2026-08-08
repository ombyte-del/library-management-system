from datetime import date, timedelta
from decimal import Decimal

import mysql
from mysql.connector.constants import flag_is_set

from database2 import get_connection


class Librarian:

    FINE_PER_DAY = Decimal("2.00")

    @staticmethod
    def book_status(copies):
        if copies == 0:
            return "out of stock"
        elif copies == 1:
            return "low stock"
        else:
            return "available"

    # common function for select queries
    def read_function(self, query, values=()):
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            cursor.execute(query, values)
            return cursor.fetchall()

        finally:
            cursor.close()
            connection.close()

    # get book data
    def book_data(self):
        q = """
            select
                book_id,
                shelf,
                book_name,
                author,
                year_of_publication,
                number_of_copies,
                available_copies,
                status
            from books
        """
        return self.read_function(q)

    # get member data
    def member_data(self):
        q = """
            select
                member_id,
                member_code,
                member_name,
                email,
                phone,
                active,
                joined_at
            from members
        """
        return self.read_function(q)

    # active loans
    def active_loan(self):
        q = """
            select
                l.loan_id,
                b.book_name,
                m.member_name,
                l.issued_on,
                l.due_on
            from loans l
            join members m on l.member_id = m.member_id
            join books b on l.book_id = b.book_id
            where l.returned_on is null
        """
        return self.read_function(q)

    # add new book
    def add_new_book(
        self,
        shelf,
        book_name,
        author,
        year_of_publication,
        copies
    ):
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            q = """
                insert into books(
                    shelf,
                    book_name,
                    author,
                    year_of_publication,
                    number_of_copies,
                    available_copies,
                    status
                )
                values (%s, %s, %s, %s, %s, %s, %s)
            """

            cursor.execute(
                q,
                (
                    shelf,
                    book_name,
                    author,
                    year_of_publication,
                    copies,
                    copies,
                    self.book_status(copies)
                )
            )

            connection.commit()

        finally:
            cursor.close()
            connection.close()

    # add new member
    def add_new_member(self, code, name, email, phone):

        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            q = """
                insert into members(
                    member_code,
                    member_name,
                    email,
                    phone
                )
                values (%s, %s, %s, %s)
            """

            cursor.execute(
                q,
                (code, name, email or None, phone)
            )

            connection.commit()

        finally:
            cursor.close()
            connection.close()

    # issue book
    def issue_book(
        self,
        member_id,
        book_id,
        due_on=None,
        notes=None
    ):

        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            connection.start_transaction()

            # check active member
            member_query = """
                select member_id
                from members
                where member_id = %s
                  and active = true
                for update
            """

            cursor.execute(member_query, (member_id,))
            member = cursor.fetchone()

            if not member:
                raise ValueError("active member not found.")

            # check book availability
            book_query = """
                select available_copies
                from books
                where book_id = %s
                for update
            """

            cursor.execute(book_query, (book_id,))
            book = cursor.fetchone()

            if not book:
                raise ValueError("book not found.")

            if book["available_copies"] < 1:
                raise ValueError("this book is out of stock.")

            # set due date
            if due_on is None:
                due_on = date.today() + timedelta(days=14)

            # insert loan record
            loan_query = """
                insert into loans(
                    book_id,
                    member_id,
                    issued_on,
                    due_on,
                    notes
                )
                values (%s, %s, %s, %s, %s)
            """

            cursor.execute(
                loan_query,
                (
                    book_id,
                    member_id,
                    date.today(),
                    due_on,
                    notes
                )
            )

            # update stock
            remaining = book["available_copies"] - 1

            update_query = """
                update books
                set available_copies = %s,
                    status = %s
                where book_id = %s
            """

            cursor.execute(
                update_query,
                (
                    remaining,
                    self.book_status(remaining),
                    book_id
                )
            )

            loan_id = cursor.lastrowid

            connection.commit()

            return loan_id

        except Exception:
            connection.rollback()
            raise

        finally:
            cursor.close()
            connection.close()

    # return book
    def submit_back_book(self, loan_id):

        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            connection.start_transaction()

            # get active loan
            query = """
                select book_id, due_on
                from loans
                where loan_id = %s
                  and returned_on is null
                for update
            """

            cursor.execute(query, (loan_id,))
            loan = cursor.fetchone()

            if not loan:
                raise ValueError("open loan not found.")

            # calculate fine
            returned_on = date.today()

            overdue_days = max(
                0,
                (returned_on - loan["due_on"]).days
            )

            fine = self.FINE_PER_DAY * overdue_days

            # update loan record
            update_loan = """
                update loans
                set returned_on = %s,
                    fine = %s
                where loan_id = %s
            """

            cursor.execute(
                update_loan,
                (
                    returned_on,
                    fine,
                    loan_id
                )
            )

            # get current copies
            book_query = """
                select available_copies
                from books
                where book_id = %s
                for update
            """

            cursor.execute(book_query, (loan["book_id"],))
            book = cursor.fetchone()

            available = book["available_copies"] + 1

            # update stock
            update_book = """
                update books
                set available_copies = %s,
                    status = %s
                where book_id = %s
            """

            cursor.execute(
                update_book,
                (
                    available,
                    self.book_status(available),
                    loan["book_id"]
                )
            )

            connection.commit()

            return fine

        except Exception:
            connection.rollback()
            raise

        finally:
            cursor.close()
            connection.close()

    # deactivate member
    def remove_member(self, member_id):

        connection = get_connection()
        cursor = connection.cursor()

        try:
            # check active loans
            query = """
                select 1
                from loans
                where member_id = %s
                  and returned_on is null
            """

            cursor.execute(query, (member_id,))

            if cursor.fetchone():
                raise ValueError(
                    "a member with an active loan cannot be deactivated."
                )

            # deactivate member
            update_query = """
                update members
                set active = false
                where member_id = %s
            """

            cursor.execute(update_query, (member_id,))

            if cursor.rowcount == 0:
                raise ValueError("member not found.")

            connection.commit()

        except Exception:
            connection.rollback()
            raise

        finally:
            cursor.close()
            connection.close()


    # function for removing book
    def remove_booK(self,book_id):
        try:
          connection = get_connection()
          cursor = connection.cursor()

          #check whether book exist
          q="""select * from books where book_id = %s"""
          cursor.execute(q, (book_id,))
          book=cursor.fetchone()
          if not book:
              print("book not found.")
              return False
          #delete book
          d_query=""" delete from books where book_id = %s"""
          cursor.execute(d_query, (book_id,))
          connection.commit()
          print("book deleted successfully.")
          return True
        except mysql.connector.Error as err:
            print("Error",err)
            return False
        finally:
             cursor.close()
             connection.close()

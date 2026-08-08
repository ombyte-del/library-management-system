create database if not exists library_inventory;
use library_inventory;

create table if not exists books (
    book_id int auto_increment primary key,
    shelf varchar(20),
    book_name varchar(30),
    author varchar(30),
    year_of_publication int ,
    number_of_copies int ,
    available_copies int ,
    status enum('Available', 'Low Stock', 'Out of Stock') not null default 'Available',
    constraint chk_book_copies check (number_of_copies >= 1 and available_copies between 0 and  number_of_copies)
);

create table if not exists members (
    member_id int auto_increment primary key,
    member_code varchar(20) not null unique,
    member_name varchar(30),
    email varchar(50),
    phone varchar(15),
    active boolean not null default true,
    joined_at timestamp not null default current_timestamp
);

create table if not exists  loans (
    loan_id int auto_increment primary key,
    book_id int not null,
    member_id int not null  ,
    issued_on DATE NOT NULL,
    due_on DATE NOT NULL,
    returned_on DATE NULL,
    fine DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    notes VARCHAR(500) NULL,
    CONSTRAINT fk_loan_book FOREIGN KEY (book_id) REFERENCES books(book_id),
    CONSTRAINT fk_loan_member FOREIGN KEY (member_id) REFERENCES members(member_id),
    CONSTRAINT chk_loan_dates CHECK (due_on >= issued_on)
);
-- creating index for fast searching

-- create index idx_books_name on books(book_name);
-- create index idx_books_author on books(author);
-- create index idx_loans_member on loans(member_id);


create or replace view inventory_overview as
select
    book_id,
    shelf,
    book_name,
    author,
    year_of_publication,
    number_of_copies,
    available_copies,
    status
from books;

create or replace view active_loans as
select
    l.loan_id,
    b.book_name,
    m.member_name,
    l.issued_on,
    l.due_on,
    greatest(datediff(curdate(), l.due_on), 0) as days_overdue
from loans as l
join books as b on b.book_id = l.book_id
join members as m on m.member_id = l.member_id
where l.returned_on is null;

insert ignore into books(book_id, shelf, book_name, author, year_of_publication, number_of_copies, available_copies, status) values
(1, 'cse-01', 'dataBase', 'dfdlk fdgfd', 2008, 3, 3, 'Available'),
(2, 'cse-02', 'cloud computing', 'efhdsk fdsh', 2018, 2, 2, 'Available'),
(3, 'cse-07', 'python', 'dfdf ff ', 1960, 4, 4, 'Available');

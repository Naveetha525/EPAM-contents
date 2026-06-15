-- Category 1 : Simple Question


--Problem #1: Write a query to display the customer number , firstname, customer√≠s date of birth . Display in a sorted order of date of birth year and within that sort by firstname.

    select custid,fname,dob from customer order by year(dob) asc, fname asc;

-- Problem #2: Write a query to display customer√≠s number, first name and middle name. The customer√≠s who don√≠t have middle name, for them display the last name. Give the alias name as Cust_Name.

    SELECT custid, fname || ' ' || COALESCE(mname, ltname) AS Cust_Name FROM customer;

-- Problem#3: Write a query to display account number, customer√≠s number, customer√≠s firstname,lastname,account opening date.

    select a.acnumber,a.custid,c.fname,c.ltname,a.aod from account a JOIN customer c ON a.custid = c.custid;

-- Problem # 4: Write a query to display the number of customer√≠s from Delhi. Give the count an alias name of Cust_Count.

    select count(*) as Cust_Count from customer where city = 'Delhi'; 

--Problem # 5: Write a query to display  the customer number, customer firstname,account number for the customer√≠s whose accounts were created after 15th of any month.

    select c.custid,c.fname,a.acnumber from account a JOIN customer c ON a.custid = c.custid where EXTRACT (day from a.aod)> 15;

--Problem # 6: Write a query to display the female customers firstname, city and account number who are not into business, service or studies.

    select c.fname,c.city,a.acnumber from account a join customer c on a.custid = c.custid where occupation not in ('Business','Services','Student') or c.occupation = 'Housewife';

--Problem # 7: Write a query to display city name and count of branches in that city. Give the count of branches an alias name of Count_Branch.

    select bcity,count(*) as Count_Branch from branch group by bcity;

--Problem # 8: Write a query to display account id, customer√≠s firstname, customer√≠s lastname for the customer√≠s whose account is Active.

    select a.acnumber,c.fname,c.ltname from account a join customer c on a.custid = c.custid where a.astatus = 'Active';

--Problem # 9: Write a query to display the customer√≠s number, customer√≠s firstname, branch id and loan amount for people who have taken loans.

    select c.custid,c.fname,l.bid,l.loan_amount from customer c inner join loan l on c.custid = l.custid;

--Problem # 10: Write a query to display customer number, customer name, account number where the account status is terminated.

    select c.custid,CONCAT(c.fname,' ',c.ltname) as Cust_Name, a.acnumber from account a join customer c on a.custid = c.custid where a.astatus = 'Terminated';

--Problem #6 : There is no such column that mentions the  gender of the customer - so I have altered the table - customer and assigned the values for that column .
-- Step 1: Add the column
ALTER TABLE customer ADD gender VARCHAR(10);

-- Step 2: Update the values in the new column
UPDATE customer SET gender = CASE 
    WHEN custid = 'C00004' THEN 'Female' 
    WHEN custid='C00008' THEN 'Female'
    ELSE 'Male'
END;

--Step 3 : getting only female candidates 
 select c.fname,c.city,a.acnumber from account a join customer c on a.custid = c.custid where occupation not in ('Business','Services','Student') and c.gender = 'Female';


--Category 2 : Medium  Questions :-

-- Problem#1: Write a query to display  the total number of  withdrawals and total number of deposits being done by customer whose registration is C00001. Give the count an alias name of Trans_Count. 

    select count(*) as Trans_Count from trandetails t join account a on t.acnumber = a.acnumber where a.custid='C00001';

-- Problem # 2: Write a query to display the customer√≠s number, customer√≠s firstname, customer√≠s city and branch city where the city of the customer and city of the branch is different. 

    select c.custid,c.fname,c.city as customer_city,b.bcity as branch_city from branch b join account a on b.bid = a.bid join customer c on a.custid = c.custid where c.city != b.bcity;

-- Problem # 3: Write a query to display the customer number, customer firstname, customer lastname who has taken loan from more then 1 bank.

    SELECT c.custid, c.fname, c.ltname FROM customer c INNER JOIN loan l ON c.custid = l.custid
GROUP BY c.custid, c.fname, c.ltname HAVING COUNT(DISTINCT l.bid) > 1;

-- Problem # 4: Write a query to display the number of client who have asked for loans but they don√≠t have any account in the bank though they are registered customers. Give the count an alias name of Count.

    select count(distinct l.custid) as Count from loan l left join account a on l.custid = a.custid where a.custid IS null;

-- Problem # 5: Write a query to display account id, and total amount deposited by each account holder ( Including the opening balance ). Give the total amount deposited an alias name of Deposit_Amount.

    select a.acnumber,a.opening_balance + SUM(t.transaction_amount) as deposit_amount from account a join trandetails t on a.acnumber = t.acnumber where t.transaction_type = 'Deposit' group by a.acnumber, a.opening_balance;

-- Problem # 6: Write a query to the count the number of customers who have registration but no account in the bank. Give the alias name as Count_Customer.

    SELECT count(c.custid) AS Count_Customer FROM customer c LEFT JOIN account a ON c.custid = a.custid WHERE a.custid IS NULL;

-- Problem # 7: Write a query to display citywise, branchwise count of accounts. For the branch where we don√≠t have any records display 0.

    SELECT b.bcity AS branch_city, b.bname AS branch_name, COUNT(a.acnumber) AS account_count FROM branch b LEFT JOIN account a
ON b.bid = a.bid GROUP BY b.bcity, b.bname ORDER BY b.bcity, b.bname;

-- Problem # 8: Write  a query to display the customer√≠s firstname who have more then 1 account.

    select c.fname from customer c join account a on c.custid=a.custid group by c.custid,c.fname having count(a.acnumber)>1;

-- Problem # 9: Write a query to display the customer√≠s firstname who have multiple accounts atleast in 2 banks.

    select c.fname from customer c inner join account a on c.custid=a.custid group by c.custid,c.fname having count(distinct a.bid)>=2;

-- Problem # 10: Display the customer number, customer name, account number and number of transactions  being made by a customer. Give the alias name for number of transactions as Count_Trans

    SELECT c.custid, CONCAT(c.fname, ' ', c.ltname) AS customer_name, a.acnumber, COUNT(t.tnumber) AS Count_Trans
FROM customer c INNER JOIN account a ON c.custid = a.custid LEFT JOIN trandetails t ON a.acnumber = t.acnumber
GROUP BY c.custid, c.fname, c.ltname, a.acnumber ORDER BY c.custid, a.acnumber;


--Category 3 : Hard Questions


-- Problem # 1: Write a query to display the  account number who has done the highest transaction. For example the account A00023 has done 5 transactions i.e. suppose 3 withdrawal and 2 deposits. Whereas the account A00024 has done 3 transactions i.e. suppose 2 withdrawals and 1 deposit. So account number of A00023 should be displayed. 

    SELECT acnumber FROM trandetails
GROUP BY acnumber ORDER BY COUNT(tnumber) DESC LIMIT 1;

-- Problem #2:Write a query to show the branch name,branch city where we have the maximum customers. For example the branch B00019 has 3 customers, B00020 has 7 and B00021 has 10. So branch id B00021 is having maximum customers. B00021 is suppose for Koramangla branch Bangalore.  So Koramangla branch should be displayed along with city name Bangalore.
 
    SELECT b.bname, b.bcity, COUNT(DISTINCT a.custid) AS cust_count FROM branch b
JOIN account a ON b.bid = a.bid GROUP BY b.bid, b.bname, b.bcity ORDER BY cust_count DESC LIMIT 1;

-- Problem#3: Write a query to show the balance amount  for account number A00001.Note: Balance amount includes account opening balance also. For example A00015 is having an opening balance of 1000. A00015 has deposited 2000 on 2012-06-12 and deposited 3000 on 2012-07-13. The same account has drawn money of 500 on 2012-08-12 , 500 on 2012-09-15, 1000 on 2012-12-17. So balance amount is 4000 i.e (1000 (opening balance)+2000+3000 ) √± (500+500+1000).

    SELECT a.acnumber, a.opening_balance  + COALESCE(SUM(CASE WHEN t.transaction_type = 'Deposit' THEN t.transaction_amount ELSE 0 END),0) - COALESCE(SUM(CASE WHEN t.transaction_type = 'Withdrawal' THEN t.transaction_amount ELSE 0 END),0) AS balance_amount
FROM account a LEFT JOIN trandetails t ON a.acnumber = t.acnumber WHERE a.acnumber = 'A00001'
GROUP BY a.acnumber, a.opening_balance;

-- Problem # 4: Write a query to display all those account number, deposit, withdrawal where withdrawal is more then deposit amount.  For example A00011 deposited 2000 rupees on 2012-12-01 and 3000 rupees on 2012-12-02. The same account i.e A00011 withdrawn 3000 rupees on 2013-01-01 and 7000 rupees on 2013-01-03. So the total deposited amount is 5000 and total withdrawal amount is 10000. So withdrawal amount is more then deposited for account number A00011.

    SELECT a.acnumber,SUM(CASE WHEN t.transaction_type = 'Deposit' THEN t.transaction_amount ELSE 0 END) AS deposit,
SUM(CASE WHEN t.transaction_type = 'Withdrawal' THEN t.transaction_amount ELSE 0 END) AS withdrawal
FROM account a JOIN trandetails t ON a.acnumber = t.acnumber
GROUP BY a.acnumber HAVING SUM(CASE WHEN t.transaction_type = 'Withdrawal' THEN t.transaction_amount ELSE 0 END) >
SUM(CASE WHEN t.transaction_type = 'Deposit' THEN t.transaction_amount ELSE 0 END);


-- Problem # 5: Write a query to display the customer number, firstname, lastname for those client where total loan amount taken is maximum and at least taken from 2 banks.For example the customer C00012 took a loan of 100000 from bank branch with id B00009 and C00012 Took a loan of 500000 from bank branch with id B00010. So total loan amount for customer C00012 is   600000. C00013 took a loan of 100000 from bank branch B00009 and 200000 from bank branch B00011.  So total loan taken is 300000. So loan taken by C00012 is more then C00013.

    SELECT c.custid,c.fname,c.ltname,SUM(l.loan_amount) from customer c join loan l on c.custid = l.custid  GROUP BY c.custid,c.fname,c.ltname having count(distinct l.bid)>=2 ORDER BY SUM(loan_amount) DESC LIMIT 1;





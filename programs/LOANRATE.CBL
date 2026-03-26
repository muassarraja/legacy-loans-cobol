       IDENTIFICATION DIVISION.
       PROGRAM-ID. LOANRATE.
      *================================================================*
      * LOANRATE - Loan Payment Calculator                              *
      * Computes monthly payment using standard amortisation formula.    *
      * M = P * [r(1+r)^n] / [(1+r)^n - 1]                             *
      *================================================================*

       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT LOAN-FILE ASSIGN TO 'LOAN-MASTER.dat'
               ORGANIZATION IS LINE SEQUENTIAL
               FILE STATUS IS WS-FILE-STATUS.

       DATA DIVISION.
       FILE SECTION.
       FD  LOAN-FILE.
       01  LOAN-FILE-RECORD            PIC X(94).

       WORKING-STORAGE SECTION.
       01  WS-FILE-STATUS              PIC XX.
       01  WS-EOF-FLAG                 PIC X VALUE 'N'.
           88  WS-EOF                  VALUE 'Y'.

       COPY LOAN.CPY.

       01  WS-MONTHLY-RATE             PIC 9(3)V9(8).
       01  WS-RATE-FACTOR              PIC 9(5)V9(8).
       01  WS-NUMERATOR                PIC S9(13)V9(8).
       01  WS-DENOMINATOR              PIC S9(13)V9(8).
       01  WS-ERROR-MSG                PIC X(80).

       01  WS-DISPLAY-PAYMENT          PIC $$$,$$$,$$9.99.

       PROCEDURE DIVISION.
       0000-MAIN.
           PERFORM 0100-OPEN-FILES
           PERFORM 0200-READ-LOAN
           PERFORM UNTIL WS-EOF
               PERFORM 1000-CALCULATE-PAYMENT
               PERFORM 0300-DISPLAY-RESULT
               PERFORM 0200-READ-LOAN
           END-PERFORM
           PERFORM 0400-CLOSE-FILES
           STOP RUN.

       0100-OPEN-FILES.
           OPEN INPUT LOAN-FILE
           IF WS-FILE-STATUS NOT = '00'
               DISPLAY 'ERROR OPENING LOAN FILE: ' WS-FILE-STATUS
               STOP RUN
           END-IF.

       0200-READ-LOAN.
           READ LOAN-FILE INTO LOAN-RECORD
               AT END SET WS-EOF TO TRUE
           END-READ.

       0300-DISPLAY-RESULT.
           IF WS-ERROR-MSG NOT = SPACES
               DISPLAY 'LOAN ' LOAN-ID ' ERROR: ' WS-ERROR-MSG
               MOVE SPACES TO WS-ERROR-MSG
           ELSE
               MOVE MONTHLY-PAYMENT TO WS-DISPLAY-PAYMENT
               DISPLAY 'LOAN ' LOAN-ID
                   ' PRINCIPAL=' PRINCIPAL-AMOUNT
                   ' RATE=' INTEREST-RATE
                   ' TERM=' LOAN-TERM-MONTHS
                   ' PAYMENT=' WS-DISPLAY-PAYMENT
           END-IF.

       0400-CLOSE-FILES.
           CLOSE LOAN-FILE.

       1000-CALCULATE-PAYMENT.
           DIVIDE INTEREST-RATE BY 1200
               GIVING WS-MONTHLY-RATE
           COMPUTE WS-RATE-FACTOR =
               (1 + WS-MONTHLY-RATE) ** LOAN-TERM-MONTHS
           COMPUTE WS-NUMERATOR =
               PRINCIPAL-AMOUNT * WS-MONTHLY-RATE * WS-RATE-FACTOR
           COMPUTE WS-DENOMINATOR =
               WS-RATE-FACTOR - 1
           DIVIDE WS-NUMERATOR BY WS-DENOMINATOR
               GIVING MONTHLY-PAYMENT
               ON SIZE ERROR
                   MOVE ZEROS TO MONTHLY-PAYMENT
                   MOVE 'SIZE ERROR IN PAYMENT CALC' TO WS-ERROR-MSG
           END-DIVIDE.

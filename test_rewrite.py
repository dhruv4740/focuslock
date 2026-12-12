import move
tests = [r'"C:\\Users\\hp\\OneDrive\\Desktop\\internship\\apply"', r'C:\Users\hp\OneDrive\Desktop\internship\x',
         'C:/Users/hp/OneDrive/Desktop/internship/x', r'c:\users\hp\onedrive\desktop\internship2',
         r'C:\Users\hp\portfolio-old', r'C:\Users\hp\portfolio.', r'C:\Users\hp\portfolio.md',
         r'C:\Users\hp\OneDrive\Desktop\random sites\portfolio\src', r'C:\Users\hp\pf-askfix',
         r'C:\Users\hp\OneDrive\Documents\GitHub\Vision_website', r'C:\Users\hp\OneDrive\Documents\GitHub\README.md',
         r'C:\\Users\\hp\\OneDrive\\Documents\\GitHub']
for t in tests:
    print(t, ' => ', move.rewrite(t)[0])

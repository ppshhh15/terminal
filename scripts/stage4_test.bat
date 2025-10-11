# Тест ls и cd
ls
cd a
ls
cd b/c
ls

# Тест head
head secret.txt
head -n 3 secret.txt
head nonexistent.txt
head .

# Тест tail
tail secret.txt
tail -n 2 secret.txt
tail README
tail /nonexistent

# Возврат и выход
cd /
ls
exit
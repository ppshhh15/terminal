# Тест раскрытия переменных окружения
echo $USER
ls $HOME
cd $HOME/Documents
ls $NONEXISTENT_VAR/file.txt
ls ${HOME}/Downloads
exit
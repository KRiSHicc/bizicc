#include <stdio.h>
#include <string.h>

void vulnerable_function(char* user_input) {
    char buffer[8]; // Буфер рассчитан всего на 7 символов + '\0'
    
    // Опасность: если в user_input будет 20 символов, 
    // они выйдут за пределы buffer и перепишут стек.
    strcpy(buffer, user_input); 
    printf("Данные в буфере: %s\n", buffer);
}

int main() {
    // Строка длиннее 8 байт вызовет сбой (Segmentation fault) или уязвимость
    char* malicious_input = "super_long_string_that_overflows_the_buffer";
    vulnerable_function(malicious_input);
    return 0;
}
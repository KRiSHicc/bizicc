#include <iostream>
#include <string>
#include <string.h>

void safe_function(const std::string& user_input) {
    // Вариант 1: Использовать std::string (память выделяется динамически, переполнение невозможно)
    std::string safe_buffer = user_input;
    std::cout << "Безопасный буфер (string): " << safe_buffer << std::endl;

    // Вариант 2: Если нужен фиксированный массив, строго ограничиваем размер
    char fixed_buffer[8];
    // strncpy копирует максимум 7 символов и оставляет место под '\0'
    strncpy(fixed_buffer, user_input.c_str(), sizeof(fixed_buffer) - 1);
    fixed_buffer[sizeof(fixed_buffer) - 1] = '\0'; // Гарантируем закрывающий ноль

    std::cout << "Безопасный фиксированный буфер: " << fixed_buffer << std::endl;
}

int main() {
    std::string malicious_input = "super_long_string_that_overflows_the_buffer";
    safe_function(malicious_input);
    return 0;
}
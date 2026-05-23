package main

import (
	"fmt"
	"sync"
	"time"
)

type SafeBankAccount struct {
	mu      sync.Mutex // Добавляем мьютекс
	Balance int
}

func (account *SafeBankAccount) Deposit(amount int) {
	// Блокируем доступ для других горутин. 
	// Пока код не дойдет до Unlock, никто больше не сможет тронуть Balance.
	account.mu.Lock()
	defer account.mu.Unlock() // Гарантируем разблокировку при выходе из функции

	currentBalance := account.Balance
	time.Sleep(1 * time.Millisecond)
	account.Balance = currentBalance + amount
}

main() {
	account := &SafeBankAccount{Balance: 100}

	go account.Deposit(50)
	go account.Deposit(50)

	time.Sleep(50 * time.Millisecond)
	// Теперь результат ВСЕГДА будет железно 200
	fmt.Printf("Безопасный итоговый баланс: %d\n", account.Balance)
}
package main

import (
	"fmt"
	"time"
)

type BankAccount struct {
	Balance int
}

func (account *BankAccount) Deposit(amount int) {
	// Имитируем задержку операции (например, запрос к БД)
	currentBalance := account.Balance
	time.Sleep(1 * time.Millisecond) 
	
	// Опасность: пока мы спали, другая горутина могла уже изменить баланс.
	// Но мы перезапишем его старым значением + amount.
	account.Balance = currentBalance + amount
}

main() {
	account := &BankAccount{Balance: 100}

	// Запускаем два одновременных пополнения по 50
	go account.Deposit(50)
	go account.Deposit(50)

	time.Sleep(50 * time.Millisecond)
	// Ожидаем 200, но из-за Race Condition скорее всего получим 150!
	fmt.Printf("Итоговый баланс: %d\n", account.Balance)
}
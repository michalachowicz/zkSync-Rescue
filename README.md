# Case Study: Ratowanie aktywów z portfeli ze skompromitowanymi kluczami prywatnymi - zkSync Airdrop

## 1. Opis problemu
Po wycieku klucza prywatnego, prawowity właściciel i atakujący dysponują równymi prawami dostępu do skompromitowanego adresu. Przy walce o odebranie airdropu wygrywa ten, kogo transakcja zostanie szybciej przetworzona przez sieć. Próba standardowego, ręcznego odbioru airdropu jest niemożliwa z powodu:

**Działania zautomatyzowanych Sweeper Botów:** Atakujący utrzymują na przejętych adresach skrypty nasłuchujące. Jakakolwiek próba przesłania na ten adres ETH w celu pokrycia kosztów gazu skutkuje natychmiastowym wyprowadzeniem tych środków przez atakującego. Brak środków na opłaty uniemożliwia standardowe wysłanie transakcji odbioru z poziomu skompromitowanego adresu.

Dodatkowym problemem jest często brak pełnych informacji, takich jak adres kontraktu z którym wymagana jest interakcja w celu odbioru.

---

## 2. Standardowe podejście
Typowym rozwiązaniem tego problemu na sieci Ethereum jest przygotowanie ”paczki” transakcji składającej się z:
* przesłania ETH na przejęty adres
* odbioru airdropu
* transferu odebranych tokenów na bezpieczny adres

Takie transakcje są umieszczane bezpośrednio po sobie, w ramach jednego bloku, przy wykorzystaniu prywatnych puli transakcji (np. Flashbots), co całkowicie omija publiczny mempool i problem sweeper bota. Funkcjonalność łączenia transakcji w paczki nie jest standardową opcją i musi być realizowana z wykorzystaniem firmy zapewniającej taką możliwość. Na sieci zkSync taka opcja jest niedostępna, więc takie podejście było niemożliwe do zastosowania.

---

## 3. Poszukiwania alternatywnego rozwiązania
Przed czasem rozpoczęcia odbiorów jedynym punktem zaczepienia do szukania rozwiązania była strona internetowa pokazująca przyszłą alokację. Analizując pakiety sieciowe przesyłane przez aplikację webową można było natrafić na adres kontraktu dystrybutora. Na podstawie treści tego kontraktu okazało się, że wprowadzona została funkcja umożliwiająca odbiór airdropu z innego adresu niż tego dla którego została przydzielona nagroda. Do takiego odbioru niezbędne było posiadanie:
* Dowodu potwierdzającego alokację tokenów dla danego adresu (Merkle Proof) - podobnie jak adres kontraktu, możliwe było to do uzyskania poprzez API wykorzystywane przez stronę internetową.
* Podpisu wygenerowanego przy pomocy adresu w imieniu którego chce się odebrać tokeny.

Skorzystanie z tej funkcji wyeliminowało potrzebę wykonywania jakiejkolwiek transakcji z przejętego adresu. 

---

## 4. Architektura Rozwiązania Ratunkowego
Stworzono własny kontrakt, który umożliwiał w ramach jednej atomowej transakcji odbiór i transfer tokenów na inny bezpieczny adres. Eliminowało to okno czasowe, w którym bot atakującego mógłby przechwycić odebrane tokeny. Wywołanie kontraktu było realizowane z zewnętrznego, bezpiecznego adresu, który pokrywał pełne koszty gazu. Dzięki temu saldo ETH na przejętym portfelu mogło wynosić 0, co zneutralizowało utrudnienia spowodowane przez sweepery atakującego. 

Aby kontrakt mógł przesłać odebrane tokeny z zagrożonego adresu, niezbędne było udzielenie approve. Było to realizowane poprzez podpis off-chain z przejętego adresu i wywołanie funkcji permit wewnątrz docelowej transakcji odbioru.

Proces odbioru składał się z kilku faz. 

### Faza 1: Pobieranie danych i generowanie podpisów
Aby maksymalnie przyspieszyć działanie, niezbędne do odebrania MerkleProof zostały pobrane z wyprzedzeniem. Wygenerowane zostały też podpisy z przejętego adresu.

### Faza 2: Prewencja
Ponieważ w trakcie odbiorów masowych airdropów sieć jest zazwyczaj przeciążona i ciężko jest z pełną pewnością przewidzieć czy podejmowane działania będą skuteczne, równolegle do działań zmierzających do odebrania tokenów były realizowane próby przeszkodzenia atakującemu w odbiorze poprzez:
* Uruchomienie własnego sweeper bota
* Unieważnienie wygenerowanych wcześniej podpisów - Podpis musi być zgodny z przechowywanym w kontrakcie licznikiem (nonce). Ponieważ atakujący również mógł się przygotować przed czasem i wygenerować taki sam podpis, na kilkanaście sekund przed odbiorem został zwiększony licznik, aby wymagany był podpis z numerem 1, a nie 0.

### Faza 3: Odbiór
Równolegle aktywne były 2 sposoby odbioru:
1. **Wykorzystujący generowane wcześniej podpisy** - jest to rozwiązanie szybsze, ponieważ nie wymaga generowania podpisów na żywo ani wysyłania zapytań o parametry potrzebne do ich generowania. Jednak nie daje pewności, że przygotowane z wyprzedzeniem podpisy są wciąż aktualne.
2. **Z generowaniem podpisów na bieżąco** - wolniejsze, ale bardziej pewne.

Aby zagwarantować możliwie jak najszybsze uwzględnienie transakcji (po otwarciu odbiorów), transakcje były wysyłane kilkukrotnie, zaczynając od kilku sekund przed otwarciem odbiorów.

---

## 5. Podsumowanie
Głównym problemem okazało się przeciążenie sieci dostawców RPC. Pomimo wykorzystania dedykowanych, prywatnych adresów RPC występowało kilkunastosekundowe opóźnienie w rozgłoszeniu transakcji do sieci, co spowodowało, że w 3 z 5 przypadków atakujący zdołali wcześniej przejąć środki.

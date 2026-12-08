; benchmark generated from python API
(set-info :status unknown)
(declare-fun gain () Int)
(assert
 (>= gain 1))
(assert
 (<= gain 1000))
(assert
 (let ((?x37 (* 65 gain)))
 (= ?x37 65)))
(assert
 (let ((?x22 (* 353 gain)))
 (= ?x22 177)))
(assert
 (let ((?x43 (* 834 gain)))
 (= ?x43 131)))
(assert
 (or (and (distinct (* 65 gain) 65) true) (and (distinct (* 176 gain) 111) true) (and (distinct (* 353 gain) 177) true) (and (distinct (* 614 gain) 261) true) (and (distinct (* 703 gain) 89) true) (and (distinct (* 834 gain) 131) true)))
(check-sat)

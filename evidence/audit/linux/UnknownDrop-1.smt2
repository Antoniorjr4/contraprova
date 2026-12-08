; benchmark generated from python API
(set-info :status unknown)
(declare-fun gain () Int)
(assert
 (>= gain 1))
(assert
 (<= gain 1000))
(assert
 (let ((?x39 (* 1 gain)))
 (= ?x39 65)))
(assert
 (let ((?x39 (* 1 gain)))
 (= ?x39 177)))
(assert
 (let ((?x39 (* 1 gain)))
 (= ?x39 131)))
(assert
 (or (and (distinct (* 1 gain) 65) true) (and (distinct (* 1 gain) 111) true) (and (distinct (* 1 gain) 177) true) (and (distinct (* 1 gain) 261) true) (and (distinct (* 1 gain) 89) true) (and (distinct (* 1 gain) 131) true)))
(check-sat)
